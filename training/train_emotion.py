"""Train Halo's core emotion models on GoEmotions and evaluate on the frozen test split.

Models:
  - Halo-Nano: from-scratch hashed n-gram neural network (EmbeddingBag + MLP).
  - Halo-Mini: MLP head over frozen MiniLM sentence embeddings.
  - Halo-Ensemble: dev-tuned blend, per-model temperature scaling, per-label Platt
    calibration, and per-label thresholds tuned on dev only.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from halo.features import hash_features, make_bag
from halo.models import EmbeddingMLP, HashedNgramNet, TextEncoder, set_cpu_threads
from halo.taxonomy import LABELS, N_LABELS, NEUTRAL
from training.common import (
    apply_platt, bootstrap_macro_f1, compute_metrics, fit_platt, fit_temperatures,
    get_embeddings, read_goemotions, save_json, set_seed, sigmoid_np, tune_thresholds,
)

SEED = 42
OUT = ROOT / "models"
OUT.mkdir(exist_ok=True)


def _bag_batch(feat_lists, idx):
    return make_bag([feat_lists[int(i)] for i in idx])


def train_nano(train_texts, Ytr, dev_texts, Ydev, n_buckets=1 << 18):
    set_seed(SEED)
    print("[nano] hashing features...", flush=True)
    t0 = time.time()
    ftr = [hash_features(t, n_buckets) for t in train_texts]
    fdev = [hash_features(t, n_buckets) for t in dev_texts]
    print(f"[nano] feature extraction {time.time() - t0:.1f}s, avg {np.mean([len(x) for x in ftr]):.1f} feats", flush=True)

    pos = Ytr.sum(axis=0)
    neg = len(Ytr) - pos
    pos_weight = torch.tensor(np.clip(np.sqrt(neg / np.maximum(pos, 1.0)), 1.0, 4.0), dtype=torch.float32)
    print("[nano] pos_weight", dict(zip(LABELS, np.round(pos_weight.numpy(), 2))), flush=True)

    model = HashedNgramNet(n_buckets=n_buckets, dim=128, hidden=256, n_labels=N_LABELS, dropout=0.25)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-5)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    Ytr_t = torch.tensor(Ytr, dtype=torch.float32)
    Ydev_t = torch.tensor(Ydev, dtype=torch.float32)
    best_ap, best_state, best_epoch = -1.0, None, 0
    rng = np.random.default_rng(SEED)
    batch_size = 256
    epochs = 16
    patience = 5

    def evaluate_dev():
        model.eval()
        outs = []
        with torch.no_grad():
            for s in range(0, len(fdev), 512):
                x, off = make_bag(fdev[s:s + 512])
                outs.append(model(x, off).numpy())
        logits = np.concatenate(outs)
        P = sigmoid_np(logits)
        from sklearn.metrics import average_precision_score
        aps = [average_precision_score(Ydev[:, j], P[:, j]) if Ydev[:, j].sum() > 0 else 0.0 for j in range(N_LABELS)]
        nll = float(nn.functional.binary_cross_entropy_with_logits(
            torch.tensor(logits), Ydev_t, reduction="mean").item())
        return float(np.mean(aps)), nll

    for epoch in range(1, epochs + 1):
        t_ep = time.time()
        model.train()
        order = rng.permutation(len(ftr))
        total = 0.0
        for s in range(0, len(order), batch_size):
            idx = order[s:s + batch_size]
            x, off = _bag_batch(ftr, idx)
            yb = Ytr_t[torch.tensor(idx)]
            opt.zero_grad()
            logits = model(x, off)
            loss = loss_fn(logits, yb)
            loss.backward()
            opt.step()
            total += float(loss.item()) * len(idx)
        dev_ap, dev_nll = evaluate_dev()
        improved = dev_ap > best_ap + 1e-4
        if improved:
            best_ap, best_epoch = dev_ap, epoch
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        print(f"[nano] epoch {epoch:02d} loss {total / len(order):.4f} dev_ap {dev_ap:.4f} dev_nll {dev_nll:.4f} ({time.time() - t_ep:.1f}s)", flush=True)
        if epoch - best_epoch >= patience:
            break
    model.load_state_dict(best_state)
    print(f"[nano] best dev macro-AP {best_ap:.4f} at epoch {best_epoch}", flush=True)
    return model, best_epoch


def train_mini(etr, Ytr, edev, Ydev, hidden=384, dropout=0.25, lr=1e-3, wd=1e-2):
    set_seed(SEED)
    pos = Ytr.sum(axis=0)
    neg = len(Ytr) - pos
    pos_weight = torch.tensor(np.clip(np.sqrt(neg / np.maximum(pos, 1.0)), 1.0, 4.0), dtype=torch.float32)
    model = EmbeddingMLP(in_dim=etr.shape[1], hidden=hidden, out_dim=N_LABELS, dropout=dropout)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=wd)
    epochs = 70
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    xtr = torch.tensor(etr, dtype=torch.float32)
    ytr = torch.tensor(Ytr, dtype=torch.float32)
    xdev = torch.tensor(edev, dtype=torch.float32)
    ydev = torch.tensor(Ydev, dtype=torch.float32)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    rng = np.random.default_rng(SEED)
    batch_size = 256
    best_ap, best_state, best_epoch = -1.0, None, 0
    from sklearn.metrics import average_precision_score

    for epoch in range(1, epochs + 1):
        model.train()
        order = rng.permutation(len(etr))
        total = 0.0
        for s in range(0, len(order), batch_size):
            idx = torch.tensor(order[s:s + batch_size])
            opt.zero_grad()
            logits = model(xtr[idx])
            loss = loss_fn(logits, ytr[idx])
            loss.backward()
            opt.step()
            total += float(loss.item()) * len(idx)
        scheduler.step()
        model.eval()
        with torch.no_grad():
            logits = model(xdev)
            nll = float(nn.functional.binary_cross_entropy_with_logits(logits, ydev).item())
            P = torch.sigmoid(logits).numpy()
        aps = [average_precision_score(Ydev[:, j], P[:, j]) if Ydev[:, j].sum() > 0 else 0.0 for j in range(N_LABELS)]
        ap = float(np.mean(aps))
        if ap > best_ap + 1e-4:
            best_ap, best_epoch = ap, epoch
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        if epoch % 10 == 0 or epoch == 1:
            print(f"[mini] epoch {epoch:02d} loss {total / len(order):.4f} dev_ap {ap:.4f} dev_nll {nll:.4f}", flush=True)
    model.load_state_dict(best_state)
    print(f"[mini] best dev macro-AP {best_ap:.4f} at epoch {best_epoch}", flush=True)
    return model, best_epoch


def predict_nano(model, texts, n_buckets):
    f = [hash_features(t, n_buckets) for t in texts]
    outs = []
    model.eval()
    with torch.no_grad():
        for s in range(0, len(f), 512):
            x, off = make_bag(f[s:s + 512])
            outs.append(model(x, off).numpy())
    return np.concatenate(outs).astype(np.float64)


def predict_mini(model, embs):
    outs = []
    model.eval()
    with torch.no_grad():
        for s in range(0, len(embs), 1024):
            outs.append(model(torch.tensor(embs[s:s + 1024], dtype=torch.float32)).numpy())
    return np.concatenate(outs).astype(np.float64)


def main():
    t_start = time.time()
    set_cpu_threads()
    set_seed(SEED)
    tr_texts, Ytr = read_goemotions("train")
    dev_texts, Ydev = read_goemotions("dev")
    test_texts, Ytest = read_goemotions("test")
    print(f"[data] train {len(tr_texts)} dev {len(dev_texts)} test {len(test_texts)}", flush=True)

    encoder = TextEncoder()
    etr = get_embeddings("go_train", tr_texts, encoder)
    edev = get_embeddings("go_dev", dev_texts, encoder)
    etest = get_embeddings("go_test", test_texts, encoder)

    n_buckets = 1 << 18
    nano, nano_epoch = train_nano(tr_texts, Ytr, dev_texts, Ydev, n_buckets=n_buckets)
    torch.save({"state_dict": nano.state_dict(), "config": {
        "n_buckets": n_buckets, "dim": 128, "hidden": 256, "n_labels": N_LABELS, "dropout": 0.25,
        "epoch": nano_epoch,
    }}, OUT / "emotion_nano.pt")

    mini, mini_epoch = train_mini(etr, Ytr, edev, Ydev)
    torch.save({"state_dict": mini.state_dict(), "config": {
        "in_dim": 384, "hidden": 384, "out_dim": N_LABELS, "dropout": 0.25, "epoch": mini_epoch,
    }}, OUT / "emotion_mini.pt")

    # Logits for all splits
    z_tr_n = predict_nano(nano, tr_texts, n_buckets)
    z_dev_n = predict_nano(nano, dev_texts, n_buckets)
    z_test_n = predict_nano(nano, test_texts, n_buckets)
    z_dev_m = predict_mini(mini, edev)
    z_test_m = predict_mini(mini, etest)

    T_n = fit_temperatures(z_dev_n, Ydev)
    T_m = fit_temperatures(z_dev_m, Ydev)
    print(f"[cal] temperatures nano={T_n:.3f} mini={T_m:.3f}", flush=True)
    zdev_n, zdev_m = z_dev_n / T_n, z_dev_m / T_m
    ztest_n, ztest_m = z_test_n / T_n, z_test_m / T_m

    # Select blend weight on dev by dev macro-F1 (thresholds tuned on dev for each w)
    best = {"w": 0.5, "dev_f1": -1.0, "dev_thresholds": None}
    for w in np.round(np.arange(0.0, 1.001, 0.05), 2):
        z = w * zdev_n + (1 - w) * zdev_m
        p = sigmoid_np(z)
        th = tune_thresholds(Ydev, p)
        f1 = compute_metrics(Ydev, p, th)["macro_f1"]
        if f1 > best["dev_f1"] + 1e-9:
            best = {"w": float(w), "dev_f1": float(f1), "dev_thresholds": th}
    w = best["w"]
    print(f"[ensemble] selected weight nano={w:.2f} mini={1 - w:.2f} (dev macro-F1 {best['dev_f1']:.4f})", flush=True)

    # Final ensemble: raw blend -> per-label Platt calibration fit on dev -> thresholds on dev
    z_dev = w * zdev_n + (1 - w) * zdev_m
    z_test = w * ztest_n + (1 - w) * ztest_m
    a, b = fit_platt(z_dev, Ydev)
    p_dev = apply_platt(z_dev, a, b)
    th = tune_thresholds(Ydev, p_dev)
    p_test = apply_platt(z_test, a, b)

    models = {
        "nano": {"logits_dev": z_dev_n, "logits_test": z_test_n, "T": T_n},
        "mini": {"logits_dev": z_dev_m, "logits_test": z_test_m, "T": T_m},
    }
    report = {
        "taxonomy": LABELS, "n_labels": N_LABELS,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset": {
            "name": "GoEmotions (Demszky et al., 2020) agreement-filtered splits",
            "train": len(tr_texts), "dev": len(dev_texts), "test": len(test_texts),
            "source": "https://github.com/google-research/google-research/tree/master/goemotions",
        },
        "protocol": {
            "seed": SEED,
            "model_selection": "dev macro average precision (patience) for base heads",
            "blend_selection": "dev macro-F1 with per-label dev thresholds",
            "calibration": "per-model temperature scaling + per-label Platt scaling on dev",
            "test_usage": "evaluated once after all choices were fixed on dev",
            "note": "GoEmotions labels are English Reddit annotators' judgments of expressed/perceived emotion, not measurements of writers' private states.",
        },
        "config": {
            "ensemble_weight_nano": w, "ensemble_weight_mini": 1.0 - w,
            "temperature_nano": T_n, "temperature_mini": T_m,
            "thresholds": [float(x) for x in th],
            "platt_a": [float(x) for x in a], "platt_b": [float(x) for x in b],
            "nano_buckets": n_buckets, "nano_epoch": nano_epoch, "mini_epoch": mini_epoch,
        },
        "dev": {
            "nano_macro_f1_at_05": compute_metrics(Ydev, sigmoid_np(z_dev_n), 0.5)["macro_f1"],
            "nano_macro_f1_tuned": compute_metrics(Ydev, sigmoid_np(z_dev_n), tune_thresholds(Ydev, sigmoid_np(z_dev_n)))["macro_f1"],
            "mini_macro_f1_at_05": compute_metrics(Ydev, sigmoid_np(z_dev_m), 0.5)["macro_f1"],
            "mini_macro_f1_tuned": compute_metrics(Ydev, sigmoid_np(z_dev_m), tune_thresholds(Ydev, sigmoid_np(z_dev_m)))["macro_f1"],
            "ensemble_macro_f1": compute_metrics(Ydev, p_dev, th)["macro_f1"],
        },
        "test": {},
    }
    for name, m in models.items():
        p05 = sigmoid_np(m["logits_test"])
        th_m = tune_thresholds(Ydev, sigmoid_np(m["logits_dev"]))
        mm = compute_metrics(Ytest, p05, 0.5)
        mt = compute_metrics(Ytest, p05, th_m)
        mm["thresholds_tuned_on_dev"] = [float(x) for x in th_m]
        report["test"][name] = {
            "at_0.5": mm, "tuned": mt,
            "macro_f1_at_05": mm["macro_f1"], "macro_f1_tuned": mt["macro_f1"],
            "macro_ap_at_05": mm["macro_ap"],
            "ece_at_05": mm["ece"], "ece_tuned": mt["ece"],
        }

    # Untuned raw blend and final calibrated blend
    p_raw_test = sigmoid_np(z_test)
    raw_m = compute_metrics(Ytest, p_raw_test, 0.5)
    cal_m = compute_metrics(Ytest, p_test, th)
    cal_m["per_label"] = [
        {**cal_m["per_label"][j], "emotion": LABELS[j]} for j in range(N_LABELS)
    ]
    cal_m["macro_f1_ci95"] = bootstrap_macro_f1(Ytest, p_test, th, n_boot=300)
    cal_m["bootstrap_resamples"] = 300
    report["test"]["ensemble"] = {
        "raw_at_0.5": raw_m,
        "final": cal_m,
        "macro_f1_at_05": raw_m["macro_f1"],
        "macro_f1_tuned": cal_m["macro_f1"],
        "macro_ap_at_05": raw_m["macro_ap"],
        "ece_at_05": raw_m["ece"],
        "ece_tuned": cal_m["ece"],
        "ece_before_platt": compute_metrics(Ytest, p_raw_test, th)["ece"],
    }
    report["test"]["summary"] = {
        name: {
            "macro_f1_at_05": report["test"][name]["macro_f1_at_05"],
            "macro_f1_tuned": report["test"][name]["macro_f1_tuned"],
            "macro_ap": report["test"][name]["macro_ap_at_05"],
            "ece_raw": report["test"][name]["ece_at_05"],
        } for name in ["nano", "mini", "ensemble"]
    }
    report["test"]["ensemble_final"] = cal_m
    # remove bulky duplicate final to keep JSON readable
    report["test"]["ensemble"].pop("final", None)

    # save dev/test probability matrices for evidence and later analysis
    np.savez_compressed(
        OUT / "emotion_test_predictions.npz",
        Y=Ytest, P_final=p_test.astype(np.float32), thresholds=th.astype(np.float32),
        P_nano=sigmoid_np(z_test_n).astype(np.float32), P_mini=sigmoid_np(z_test_m).astype(np.float32),
        test_texts=np.array(test_texts, dtype=object),
    )
    # Final config used by runtime
    save_json(OUT / "emotion_config.json", {
        "taxonomy": LABELS, "n_labels": N_LABELS,
        "nano": {"file": "emotion_nano.pt", "n_buckets": n_buckets, "dim": 128, "hidden": 256, "dropout": 0.25},
        "mini": {"file": "emotion_mini.pt", "in_dim": 384, "hidden": 384, "out_dim": N_LABELS, "dropout": 0.25},
        "weight_nano": w, "weight_mini": 1.0 - w,
        "temperature_nano": T_n, "temperature_mini": T_m,
        "thresholds": [float(x) for x in th],
        "platt_a": [float(x) for x in a], "platt_b": [float(x) for x in b],
        "version": "halo-0.1.0",
    })
    save_json(OUT / "emotion_report.json", report)
    print("\n=== TEST SUMMARY ===", flush=True)
    for name in ["nano", "mini", "ensemble"]:
        s = report["test"]["summary"][name]
        print(f"{name:9s} macroF1@.5 {s['macro_f1_at_05']:.4f}  tuned {s['macro_f1_tuned']:.4f}  macroAP {s['macro_ap']:.4f}  ECE(raw) {s['ece_raw']:.4f}", flush=True)
    print(f"final ensemble ECE {cal_m['ece']:.4f}  CI95 {cal_m['macro_f1_ci95']}  total {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
