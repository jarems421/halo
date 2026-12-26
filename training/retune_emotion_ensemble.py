"""Re-tune Halo's emotion ensemble on dev with the open RoBERTa component included.

Choices are still made on GoEmotions dev only. The frozen test split is evaluated
after weights, temperatures, Platt parameters, and thresholds are fixed.
"""

from __future__ import annotations

import json
import sys
import time
from itertools import product
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from halo.features import hash_features, make_bag
from halo.models import EmbeddingMLP, HashedNgramNet, set_cpu_threads
from halo.taxonomy import LABELS, N_LABELS
from training.common import (
    apply_platt, bootstrap_macro_f1, compute_metrics, fit_platt, fit_temperatures,
    read_goemotions, save_json, set_seed, sigmoid_np, tune_thresholds,
)

OUT = ROOT / "models"
CACHE = ROOT / ".cache"


def tune_fast(Y, P, thresholds_grid):
    out = np.full(Y.shape[1], 0.5, dtype=np.float64)
    for j in range(Y.shape[1]):
        y = Y[:, j] > 0
        npos = int(y.sum())
        if npos == 0:
            continue
        p = P[:, j]
        best, bt = -1.0, 0.5
        for t in thresholds_grid:
            pred = p >= t
            tp = int(np.count_nonzero(pred & y))
            fp = int(np.count_nonzero(pred & ~y))
            fn = npos - tp
            den = 2 * tp + fp + fn
            f1 = (2.0 * tp / den) if den else 0.0
            if f1 > best + 1e-12 or (abs(f1 - best) <= 1e-12 and abs(t - 0.5) < abs(bt - 0.5)):
                best, bt = f1, float(t)
        out[j] = bt
    return out


def macro_f1_fast(Y, P, th):
    pred = P >= th[None, :]
    y = Y > 0
    tp = np.count_nonzero(pred & y, axis=0).astype(float)
    fp = np.count_nonzero(pred & ~y, axis=0).astype(float)
    fn = np.count_nonzero(~pred & y, axis=0).astype(float)
    den = 2 * tp + fp + fn
    f1 = np.divide(2 * tp, den, out=np.zeros_like(tp), where=den > 0)
    return float(f1.mean())


def predict_nano(model, texts, n_buckets):
    feats = [hash_features(t, n_buckets) for t in texts]
    outs = []
    model.eval()
    with torch.no_grad():
        for s in range(0, len(feats), 512):
            x, off = make_bag(feats[s:s + 512])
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
    t0 = time.time()
    set_cpu_threads()
    set_seed(42)
    old_report = json.loads((OUT / "emotion_report.json").read_text())
    cfg = json.loads((OUT / "emotion_config.json").read_text())

    dev_texts, Ydev = read_goemotions("dev")
    test_texts, Ytest = read_goemotions("test")
    edev = np.load(CACHE / "go_dev.npy")
    etest = np.load(CACHE / "go_test.npy")

    nano = HashedNgramNet(n_labels=N_LABELS, **{k: cfg["nano"][k] for k in ("n_buckets", "dim", "hidden", "dropout")})
    nano.load_state_dict(torch.load(OUT / cfg["nano"]["file"], map_location="cpu", weights_only=True)["state_dict"])
    mini = EmbeddingMLP(in_dim=384, hidden=cfg["mini"]["hidden"], out_dim=N_LABELS, dropout=cfg["mini"]["dropout"])
    mini.load_state_dict(torch.load(OUT / cfg["mini"]["file"], map_location="cpu", weights_only=True)["state_dict"])

    raw_dev = {
        "nano": predict_nano(nano, dev_texts, cfg["nano"]["n_buckets"]),
        "mini": predict_mini(mini, edev),
        "roberta": np.load(OUT / "roberta_dev_logits.npy").astype(np.float64),
    }
    raw_test = {
        "nano": predict_nano(nano, test_texts, cfg["nano"]["n_buckets"]),
        "mini": predict_mini(mini, etest),
        "roberta": np.load(OUT / "roberta_test_logits.npy").astype(np.float64),
    }
    names = ["nano", "mini", "roberta"]
    temps = {k: fit_temperatures(raw_dev[k], Ydev) for k in names}
    print("[retune] temperatures:", {k: round(v, 4) for k, v in temps.items()}, flush=True)
    zdev = {k: raw_dev[k] / temps[k] for k in names}
    ztest = {k: raw_test[k] / temps[k] for k in names}

    grid_w = np.round(np.arange(0.0, 1.001, 0.05), 2)
    grid_th = np.round(np.arange(0.06, 0.96, 0.02), 3)
    best = {"f1": -1.0, "weights": None}
    for wn, wm in product(grid_w, grid_w):
        wr = round(1.0 - wn - wm, 2)
        if wr < -1e-9:
            continue
        wr = max(0.0, wr)
        z = wn * zdev["nano"] + wm * zdev["mini"] + wr * zdev["roberta"]
        p = sigmoid_np(z)
        th = tune_fast(Ydev, p, grid_th)
        f1 = macro_f1_fast(Ydev, p, th)
        if f1 > best["f1"] + 1e-9:
            best = {"f1": f1, "weights": {"nano": float(wn), "mini": float(wm), "roberta": float(wr)}}
    weights = best["weights"]
    print(f"[retune] selected weights {weights} (dev macro-F1 {best['f1']:.4f})", flush=True)

    z_dev = sum(weights[k] * zdev[k] for k in names)
    z_test = sum(weights[k] * ztest[k] for k in names)
    a, b = fit_platt(z_dev, Ydev)
    p_dev = apply_platt(z_dev, a, b)
    th = tune_thresholds(Ydev, p_dev)
    p_test = apply_platt(z_test, a, b)
    cal = compute_metrics(Ytest, p_test, th)
    cal["per_label"] = [{**cal["per_label"][j], "emotion": LABELS[j]} for j in range(N_LABELS)]
    cal["macro_f1_ci95"] = bootstrap_macro_f1(Ytest, p_test, th, n_boot=300)
    cal["bootstrap_resamples"] = 300
    print(f"[retune] final test macro-F1 {cal['macro_f1']:.4f} CI {cal['macro_f1_ci95']} ECE {cal['ece']:.4f} macro-AP {cal['macro_ap']:.4f}", flush=True)

    summary, test_blocks = {}, {}
    raw_report = json.loads((OUT / "roberta_component_raw.json").read_text()) if (OUT / "roberta_component_raw.json").exists() else {}
    for k in names:
        p05 = sigmoid_np(raw_test[k])
        thk = tune_thresholds(Ydev, sigmoid_np(raw_dev[k]))
        m05 = compute_metrics(Ytest, p05, 0.5)
        mt = compute_metrics(Ytest, p05, thk)
        # Save the raw component blocks; tuned thresholds come from dev.
        summary[k] = {
            "macro_f1_at_05": m05["macro_f1"], "macro_f1_tuned": mt["macro_f1"],
            "macro_ap": m05["macro_ap"], "ece_raw": m05["ece"],
        }
        if k == "roberta":
            test_blocks[k] = {
                "note": "Open-source SamLowe/roberta-base-go_emotions (MIT) as a third base component, not trained by this project.",
                "at_0.5": m05, "tuned": mt,
                "macro_f1_at_05": m05["macro_f1"], "macro_f1_tuned": mt["macro_f1"],
                "macro_ap_at_05": m05["macro_ap"], "ece_at_05": m05["ece"], "ece_tuned": mt["ece"],
            }
        else:
            test_blocks[k] = old_report["test"].get(k, {
                "at_0.5": m05, "tuned": mt,
                "macro_f1_at_05": m05["macro_f1"], "macro_f1_tuned": mt["macro_f1"],
                "macro_ap_at_05": m05["macro_ap"], "ece_at_05": m05["ece"], "ece_tuned": mt["ece"],
            })
        print(f"[retune] {k:8s} @0.5 {m05['macro_f1']:.4f}  tuned {mt['macro_f1']:.4f}  AP {m05['macro_ap']:.4f}  ECE {m05['ece']:.4f}", flush=True)

    p_raw_test = sigmoid_np(z_test)
    raw_m = compute_metrics(Ytest, p_raw_test, 0.5)
    summary["ensemble"] = {
        "macro_f1_at_05": raw_m["macro_f1"], "macro_f1_tuned": cal["macro_f1"],
        "macro_ap": raw_m["macro_ap"], "ece_raw": raw_m["ece"],
    }
    prev_2model = old_report["test"].get("ensemble", {})
    new_report = {
        "taxonomy": LABELS, "n_labels": N_LABELS,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset": old_report["dataset"],
        "protocol": {
            "seed": 42,
            "components": "nano (from-scratch hashed n-gram net), mini (MLP over frozen MiniLM embeddings), roberta (open SamLowe/roberta-base-go_emotions checkpoint, MIT)",
            "model_selection": "dev macro average precision for the trained heads; dev macro-F1 (with per-label dev thresholds) for ensemble weights",
            "calibration": "per-component temperature scaling + per-label Platt scaling, all fitted on dev",
            "test_usage": "evaluated once after weights, temperatures, Platt parameters and thresholds were fixed on dev",
            "note": "RoBERTa component is pretrained by its original authors on GoEmotions; it is disclosed separately and not claimed as from-scratch work. GoEmotions labels are English Reddit annotators' judgments of expressed/perceived emotion.",
        },
        "config": {
            "ensemble_weight_nano": weights["nano"], "ensemble_weight_mini": weights["mini"],
            "ensemble_weight_roberta": weights["roberta"],
            "weights": weights, "temperatures": temps,
            "temperature_nano": temps["nano"], "temperature_mini": temps["mini"], "temperature_roberta": temps["roberta"],
            "thresholds": [float(x) for x in th], "platt_a": [float(x) for x in a], "platt_b": [float(x) for x in b],
            "nano_buckets": cfg["nano"]["n_buckets"], "nano_epoch": cfg["nano"].get("epoch", cfg.get("nano_epoch")),
            "mini_epoch": cfg["mini"].get("epoch", cfg.get("mini_epoch")),
            "roberta_dir": "roberta_goemotions", "roberta_source": "SamLowe/roberta-base-go_emotions",
        },
        "dev": {
            **old_report.get("dev", {}),
            "ensemble_macro_f1_dev_selected": best["f1"],
        },
        "test": {
            **test_blocks,
            "ensemble": {
                "raw_at_0.5": raw_m,
                "macro_f1_at_05": raw_m["macro_f1"], "macro_f1_tuned": cal["macro_f1"],
                "macro_ap_at_05": raw_m["macro_ap"], "ece_at_05": raw_m["ece"],
                "ece_before_platt": compute_metrics(Ytest, p_raw_test, th)["ece"],
                "ece_tuned": cal["ece"],
            },
            "summary": summary,
            "ensemble_final": cal,
            "previous_2model_ensemble": {
                "macro_f1_at_05": prev_2model.get("macro_f1_at_05"),
                "macro_f1_tuned": prev_2model.get("macro_f1_tuned"),
                "macro_ap_at_05": prev_2model.get("macro_ap_at_05"),
                "ece_at_05": prev_2model.get("ece_at_05"),
                "ece_final": prev_2model.get("ece_tuned"),
                "note": "Halo-Nano + MiniLM head only, before the open RoBERTa component was added. Kept for transparency.",
            },
        },
    }
    save_json(OUT / "emotion_report.json", new_report)
    save_json(OUT / "emotion_config.json", {
        "taxonomy": LABELS, "n_labels": N_LABELS, "version": "0.1.0",
        "nano": {"file": "emotion_nano.pt", "n_buckets": cfg["nano"]["n_buckets"], "dim": cfg["nano"]["dim"],
                 "hidden": cfg["nano"]["hidden"], "dropout": cfg["nano"]["dropout"]},
        "mini": {"file": "emotion_mini.pt", "in_dim": 384, "hidden": cfg["mini"]["hidden"],
                 "out_dim": N_LABELS, "dropout": cfg["mini"]["dropout"]},
        "roberta": {"dir": "roberta_goemotions", "source": "SamLowe/roberta-base-go_emotions", "max_length": 96},
        "weights": weights, "temperatures": temps,
        "weight_nano": weights["nano"], "weight_mini": weights["mini"], "weight_roberta": weights["roberta"],
        "temperature_nano": temps["nano"], "temperature_mini": temps["mini"], "temperature_roberta": temps["roberta"],
        "thresholds": [float(x) for x in th],
        "platt_a": [float(x) for x in a], "platt_b": [float(x) for x in b],
    })
    np.savez_compressed(
        OUT / "emotion_test_predictions.npz",
        Y=Ytest, P_final=p_test.astype(np.float32), thresholds=th.astype(np.float32),
        P_nano=sigmoid_np(ztest["nano"]).astype(np.float32),
        P_mini=sigmoid_np(ztest["mini"]).astype(np.float32),
        P_roberta=sigmoid_np(ztest["roberta"]).astype(np.float32),
        test_texts=np.array(test_texts, dtype=object),
    )
    print(f"[retune] done in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
