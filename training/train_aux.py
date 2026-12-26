"""Train auxiliary heads for Halo: 21-dim appraisal, emotion intensity, and valence.

Appraisal: crowd-enVENT generation corpus (CC BY 4.0; Troiano et al., 2023),
using the original paper's split procedure (seed 3141592654, validation text IDs
removed). Test split is held out.

Intensity: SemEval-2018 Task 1 EI-reg English train/dev/test-gold (anger, fear,
joy, sadness), test-gold filtered to official 2018-En-<digits> IDs.

Valence: SemEval-2018 Task 1 V-reg English train/dev/test-gold, same filter.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from scipy.stats import pearsonr
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from halo.features import hash_features, make_bag
from halo.models import EmbeddingMLP, HashedNgramNet, ScalarMLP, TextEncoder, set_cpu_threads
from halo.taxonomy import APPRAISAL_DIMS, LABEL_INDEX, LABELS
from training.common import get_embeddings, save_json, set_seed, sigmoid_np

OUT = ROOT / "models"
DATA = ROOT / "data"
SEED = 42
SEMEVAL_EMOTIONS = ["anger", "fear", "joy", "sadness"]
APPRAISAL_N = len(APPRAISAL_DIMS)


def read_semeval(path: Path, official_only: bool = False):
    texts, scores, ids = [], [], []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader)
        for row in reader:
            if len(row) < 4:
                continue
            rid, tweet, _dim, score = row[0], row[1], row[2], row[3]
            if official_only and not re.match(r"^2018-En-\d+$", rid):
                continue
            try:
                s = float(score)
            except ValueError:
                continue
            texts.append(tweet)
            scores.append(float(np.clip(s, 0.0, 1.0)))
            ids.append(rid)
    return texts, np.array(scores, dtype=np.float32), ids


def train_scalar_head(xtr, ytr, xdev, ydev, seed=42, epochs=90, patience=14,
                      lr=1e-3, wd=1e-3, hidden=256, dropout=0.25, label=""):
    set_seed(seed)
    torch.manual_seed(seed)
    model = ScalarMLP(in_dim=xtr.shape[1], hidden=hidden, dropout=dropout)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    Xtr = torch.tensor(xtr, dtype=torch.float32)
    ytr_t = torch.tensor(ytr, dtype=torch.float32)
    Xdev = torch.tensor(xdev, dtype=torch.float32)
    ydev_t = torch.tensor(ydev, dtype=torch.float32)
    loss_fn = nn.BCEWithLogitsLoss()
    rng = np.random.default_rng(seed)
    best_loss, best_state, best_epoch = 1e9, None, 0
    batch = 128
    for epoch in range(1, epochs + 1):
        model.train()
        order = rng.permutation(len(xtr))
        for s in range(0, len(order), batch):
            idx = torch.tensor(order[s:s + batch])
            opt.zero_grad()
            loss = loss_fn(model(Xtr[idx]), ytr_t[idx])
            loss.backward()
            opt.step()
        sched.step()
        model.eval()
        with torch.no_grad():
            dev_loss = float(loss_fn(model(Xdev), ydev_t).item())
        if dev_loss < best_loss - 1e-5:
            best_loss, best_epoch = dev_loss, epoch
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        if epoch - best_epoch >= patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        pred_dev = torch.sigmoid(model(Xdev)).numpy()
    print(f"[aux] {label}: best epoch {best_epoch}, dev BCE {best_loss:.4f}, dev r {pearsonr(pred_dev, ydev)[0]:.3f}", flush=True)
    return model, best_epoch


def predict_scalar(model, x):
    model.eval()
    with torch.no_grad():
        return torch.sigmoid(model(torch.tensor(x, dtype=torch.float32))).numpy()


# ----------------------------------------------------------------------------- intensity / valence

def prepare_semeval_intensity(encoder):
    all_texts, uniq = [], {}
    split_data = {}
    for split in ["train", "dev", "test-gold"]:
        for e in SEMEVAL_EMOTIONS:
            path = DATA / "semeval2018" / f"EI-reg-En-{e}-{split}.txt"
            texts, scores, ids = read_semeval(path, official_only=(split == "test-gold"))
            split_data[(split, e)] = (texts, scores, ids)
            for t in texts:
                if t not in uniq:
                    uniq[t] = len(uniq)
                    all_texts.append(t)
    embs = get_embeddings("semeval_intensity_texts", all_texts, encoder)
    return split_data, uniq, embs


def train_intensity(encoder):
    print("\n[aux] === Emotion intensity (SemEval-2018 EI-reg) ===", flush=True)
    split_data, uniq, embs = prepare_semeval_intensity(encoder)
    heads, report = {}, {"dataset": "SemEval-2018 Task 1 EI-reg English", "targets": {}, "head": {}}
    for e in SEMEVAL_EMOTIONS:
        t_tr, y_tr, _ = split_data[("train", e)]
        t_dev, y_dev, _ = split_data[("dev", e)]
        t_te, y_te, ids_te = split_data[("test-gold", e)]
        x_tr = embs[[uniq[t] for t in t_tr]]
        x_dev = embs[[uniq[t] for t in t_dev]]
        x_te = embs[[uniq[t] for t in t_te]]
        model, ep = train_scalar_head(x_tr, y_tr, x_dev, y_dev, label=f"intensity/{e}")
        p_dev = predict_scalar(model, x_dev)
        p_te = predict_scalar(model, x_te)
        r_dev = float(pearsonr(p_dev, y_dev)[0])
        r_te = float(pearsonr(p_te, y_te)[0])
        mae = float(np.mean(np.abs(p_te - y_te)))
        report["targets"][e] = {
            "n_train": len(t_tr), "n_dev": len(t_dev), "n_test": len(t_te),
            "dev_pearson_r": r_dev, "test_pearson_r": r_te, "test_mae": mae,
            "test_pred_mean": float(p_te.mean()), "test_gold_mean": float(y_te.mean()),
        }
        print(f"[intensity] {e}: test r={r_te:.3f} MAE={mae:.3f} (n={len(t_te)})", flush=True)
        heads[e] = {k: v.detach().clone() for k, v in model.state_dict().items()}
    rs = [v["test_pearson_r"] for v in report["targets"].values()]
    report["head"] = {"hidden": 256, "dropout": 0.25, "test_mean_pearson_r": float(np.mean(rs))}
    report["note"] = "Each head predicts intensity of a target emotion conditional on that emotion being present. The test split is frozen and official-ID filtered."
    save_json(OUT / "intensity_report.json", report)

    # External check: does the GoEmotions presence classifier rank SemEval intensity?
    ext = {}
    try:
        cfg = json.loads((OUT / "emotion_config.json").read_text())
        # unique test texts across the four emotion files
        te_texts, te_uniq = [], {}
        for e in SEMEVAL_EMOTIONS:
            for t in split_data[("test-gold", e)][0]:
                if t not in te_uniq:
                    te_uniq[t] = len(te_texts)
                    te_texts.append(t)
        te_emb = embs[[uniq[t] for t in te_texts]]
        nano = HashedNgramNet(n_labels=cfg["n_labels"], **{k: cfg["nano"][k] for k in ["n_buckets", "dim", "hidden", "dropout"]})
        nano.load_state_dict(torch.load(OUT / cfg["nano"]["file"], map_location="cpu", weights_only=True)["state_dict"])
        nano.eval()
        f = [hash_features(t, cfg["nano"]["n_buckets"]) for t in te_texts]
        outs = []
        with torch.no_grad():
            for s in range(0, len(f), 512):
                x, off = make_bag(f[s:s + 512])
                outs.append(nano(x, off).numpy())
        zn = np.concatenate(outs) / cfg["temperature_nano"]
        mini = EmbeddingMLP(in_dim=cfg["mini"]["in_dim"], hidden=cfg["mini"]["hidden"], out_dim=cfg["mini"]["out_dim"], dropout=cfg["mini"]["dropout"])
        mini.load_state_dict(torch.load(OUT / cfg["mini"]["file"], map_location="cpu", weights_only=True)["state_dict"])
        mini.eval()
        with torch.no_grad():
            zm = mini(torch.tensor(te_emb, dtype=torch.float32)).numpy() / cfg["temperature_mini"]
        z = cfg["weight_nano"] * zn + cfg["weight_mini"] * zm
        p = sigmoid_np(z * np.array(cfg["platt_a"])[None, :] + np.array(cfg["platt_b"])[None, :])
        for e in SEMEVAL_EMOTIONS:
            t_te, y_te, _ = split_data[("test-gold", e)]
            idxs = [te_uniq[t] for t in t_te]
            pe = p[idxs, LABEL_INDEX[e]]
            ext[e] = {
                "presence_pearson_r": float(pearsonr(pe, y_te)[0]),
                "presence_times_intensity_pearson_r": float(pearsonr(pe * predict_scalar_from_heads(heads, e, x_te=te_emb[idxs]), y_te)[0]),
            }
        ext["mean_presence_pearson_r"] = float(np.mean([v["presence_pearson_r"] for k, v in ext.items() if k != "mean_presence_pearson_r"]))
        print("[intensity] external GoEmotions presence r by emotion:", {k: round(v["presence_pearson_r"], 3) for k, v in ext.items() if isinstance(v, dict)}, flush=True)
    except Exception as exc:
        ext = {"error": f"not computed: {exc}"}
        print("[intensity] external check failed:", exc, flush=True)
    report["external_goemotions_check"] = ext
    save_json(OUT / "intensity_report.json", report)
    torch.save({"heads": heads, "config": {"in_dim": 384, "hidden": 256, "dropout": 0.25}}, OUT / "intensity_heads.pt")
    return report


def predict_scalar_from_heads(heads, emotion, x_te):
    model = ScalarMLP(in_dim=384, hidden=256, dropout=0.25)
    model.load_state_dict(heads[emotion])
    return predict_scalar(model, x_te)


def train_valence(encoder):
    print("\n[aux] === Valence (SemEval-2018 V-reg) ===", flush=True)
    splits = {}
    all_texts, uniq = [], {}
    for split in ["train", "dev", "test-gold"]:
        path = DATA / "semeval2018" / f"Valence-reg-En-{split}.txt"
        texts, scores, ids = read_semeval(path, official_only=(split == "test-gold"))
        splits[split] = (texts, scores)
        for t in texts:
            if t not in uniq:
                uniq[t] = len(all_texts)
                all_texts.append(t)
    embs = get_embeddings("semeval_valence_texts", all_texts, encoder)

    def xy(split):
        texts, scores = splits[split]
        return embs[[uniq[t] for t in texts]], scores

    x_tr, y_tr = xy("train")
    x_dev, y_dev = xy("dev")
    x_te, y_te = xy("test-gold")
    model, ep = train_scalar_head(x_tr, y_tr, x_dev, y_dev, label="valence")
    p_dev = predict_scalar(model, x_dev)
    p_te = predict_scalar(model, x_te)
    report = {
        "dataset": "SemEval-2018 Task 1 V-reg English (valence of tweets)",
        "n_train": len(y_tr), "n_dev": len(y_dev), "n_test": len(y_te),
        "dev_pearson_r": float(pearsonr(p_dev, y_dev)[0]),
        "test_pearson_r": float(pearsonr(p_te, y_te)[0]),
        "test_mae": float(np.mean(np.abs(p_te - y_te))),
        "hidden": 256, "dropout": 0.25, "best_epoch": ep,
        "note": "Valence scores in SemEval-2018 range from negative to positive; scores here are normalized to [0,1] as released in the task files.",
    }
    print(f"[valence] test r={report['test_pearson_r']:.3f} MAE={report['test_mae']:.3f} (n={len(y_te)})", flush=True)
    save_json(OUT / "valence_report.json", report)
    torch.save({"state_dict": {k: v.detach().clone() for k, v in model.state_dict().items()},
                "config": {"in_dim": 384, "hidden": 256, "dropout": 0.25}}, OUT / "valence_head.pt")
    return report


# ----------------------------------------------------------------------------- appraisal

def load_crowd_envent():
    gen_path = DATA / "crowd-enVent" / "corpus" / "crowd-enVent_generation.tsv"
    val_path = DATA / "crowd-enVent" / "corpus" / "crowd-enVent_validation.tsv"
    with open(gen_path, newline="", encoding="utf-8-sig") as f:
        gen = list(csv.DictReader(f, delimiter="\t"))
    with open(val_path, newline="", encoding="utf-8-sig") as f:
        val = list(csv.DictReader(f, delimiter="\t"))
    val_ids = {r["text_id"] for r in val}
    rest = [r for r in gen if r["text_id"] not in val_ids]
    idx = np.arange(len(rest))
    SEED_SPLIT = 3141592654
    idx_train, idx_rest = train_test_split(idx, test_size=0.2, random_state=SEED_SPLIT)
    idx_test, idx_val = train_test_split(idx_rest, test_size=0.5, random_state=SEED_SPLIT)
    splits = {
        "train": [rest[i] for i in idx_train],
        "val": [rest[i] for i in idx_val],
        "test": [rest[i] for i in idx_test],
    }
    return splits


def train_appraisal(encoder):
    print("\n[aux] === Appraisal (crowd-enVENT, 21 dimensions) ===", flush=True)
    splits = load_crowd_envent()
    texts = {k: [(r.get("hidden_emo_text") or r.get("generated_text") or "").strip() for r in rows] for k, rows in splits.items()}
    targets = {}
    for k, rows in splits.items():
        Y = np.zeros((len(rows), APPRAISAL_N), dtype=np.float32)
        for i, r in enumerate(rows):
            for j, dim in enumerate(APPRAISAL_DIMS):
                Y[i, j] = (float(r[dim]) - 1.0) / 4.0
        targets[k] = np.clip(Y, 0.0, 1.0)
    embs = {
        "train": get_embeddings("crowd_train", texts["train"], encoder),
        "val": get_embeddings("crowd_val", texts["val"], encoder),
        "test": get_embeddings("crowd_test", texts["test"], encoder),
    }
    print(f"[appraisal] split sizes: { {k: len(v) for k, v in texts.items()} }", flush=True)

    set_seed(SEED)
    torch.manual_seed(SEED)
    model = EmbeddingMLP(in_dim=384, hidden=384, out_dim=APPRAISAL_N, dropout=0.25)
    opt = torch.optim.AdamW(model.parameters(), lr=7e-4, weight_decay=1e-2)
    epochs = 80
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    loss_fn = nn.BCEWithLogitsLoss()
    Xtr = torch.tensor(embs["train"], dtype=torch.float32)
    Ytr = torch.tensor(targets["train"], dtype=torch.float32)
    Xval = torch.tensor(embs["val"], dtype=torch.float32)
    Yval = torch.tensor(targets["val"], dtype=torch.float32)
    batch = 128
    rng = np.random.default_rng(SEED)
    best_loss, best_state, best_epoch = 1e9, None, 0
    patience = 14
    for epoch in range(1, epochs + 1):
        model.train()
        order = rng.permutation(len(Xtr))
        for s in range(0, len(order), batch):
            idx = torch.tensor(order[s:s + batch])
            opt.zero_grad()
            loss = loss_fn(model(Xtr[idx]), Ytr[idx])
            loss.backward()
            opt.step()
        sched.step()
        model.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(model(Xval), Yval).item())
        if val_loss < best_loss - 1e-5:
            best_loss, best_epoch = val_loss, epoch
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        if epoch % 10 == 0 or epoch == 1:
            print(f"[appraisal] epoch {epoch:02d} val_bce {val_loss:.4f}", flush=True)
        if epoch - best_epoch >= patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        p_val = torch.sigmoid(model(Xval)).numpy()
        p_te = torch.sigmoid(model(torch.tensor(embs["test"], dtype=torch.float32))).numpy()
    per_dim = {}
    for j, dim in enumerate(APPRAISAL_DIMS):
        r_val = float(pearsonr(p_val[:, j], targets["val"][:, j])[0])
        r_te = float(pearsonr(p_te[:, j], targets["test"][:, j])[0])
        mae = float(np.mean(np.abs(p_te[:, j] - targets["test"][:, j])) * 4.0)
        per_dim[dim] = {"val_pearson_r": r_val, "test_pearson_r": r_te, "test_mae_1to5_scale": mae}
    rs = [v["test_pearson_r"] for v in per_dim.values()]
    report = {
        "dataset": "crowd-enVENT (Troiano, Oberlander & Klinger, 2023), CC BY 4.0",
        "split_protocol": "Validation text IDs removed; 80/10/10 split with seed 3141592654, reproducing the paper's scripts/create_splits.py",
        "input_text": "hidden_emo_text (emotion words masked in the corpus)",
        "n_train": len(texts["train"]), "n_val": len(texts["val"]), "n_test": len(texts["test"]),
        "hidden": 384, "dropout": 0.25, "best_epoch": best_epoch, "best_val_bce": best_loss,
        "test_mean_pearson_r": float(np.mean(rs)),
        "test_median_pearson_r": float(np.median(rs)),
        "test_mean_mae_1to5": float(np.mean([v["test_mae_1to5_scale"] for v in per_dim.values()])),
        "per_dimension": per_dim,
        "output_range": "0..1 (normalized from the corpus's 1..5 author ratings)",
        "note": "Crowd-enVENT author appraisals describe self-generated emotion-inducing events. This head estimates appraisal dimensions from text and is evaluated on held-out author-labelled events.",
    }
    print(f"[appraisal] test mean r={report['test_mean_pearson_r']:.3f} median r={report['test_median_pearson_r']:.3f} MAE(1-5)={report['test_mean_mae_1to5']:.2f}", flush=True)
    save_json(OUT / "appraisal_report.json", report)
    torch.save({"state_dict": {k: v.detach().clone() for k, v in model.state_dict().items()},
                "config": {"in_dim": 384, "hidden": 384, "out_dim": APPRAISAL_N, "dropout": 0.25}}, OUT / "appraisal_head.pt")
    return report


def main():
    t0 = time.time()
    set_cpu_threads()
    set_seed(SEED)
    encoder = TextEncoder()
    train_intensity(encoder)
    train_valence(encoder)
    train_appraisal(encoder)
    print(f"\n[aux] done in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
