"""Shared data loading, metrics, calibration, and embedding cache helpers."""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CACHE = ROOT / ".cache"
CACHE.mkdir(exist_ok=True)


def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
    except Exception:
        pass


def read_goemotions(split: str):
    from halo.taxonomy import N_LABELS

    path = ROOT / "data" / f"{split}.tsv"
    texts, labels = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            texts.append(parts[0])
            y = np.zeros(N_LABELS, dtype=np.float32)
            for idx in parts[1].split(","):
                y[int(idx)] = 1.0
            labels.append(y)
    return texts, np.stack(labels)


def get_embeddings(cache_name: str, texts, encoder=None) -> np.ndarray:
    """Encode texts once and cache the L2-normalized embeddings in .cache/."""
    cache_path = CACHE / f"{cache_name}.npy"
    if cache_path.exists():
        arr = np.load(cache_path)
        if arr.shape[0] == len(texts):
            return arr
    if encoder is None:
        from halo.models import TextEncoder
        encoder = TextEncoder()
    t0 = time.time()
    arr = encoder.encode(texts)
    np.save(cache_path, arr)
    print(f"[cache] {cache_name}: {arr.shape} in {time.time() - t0:.1f}s", flush=True)
    return arr


def tune_thresholds(Y: np.ndarray, P: np.ndarray, grid=None) -> np.ndarray:
    from sklearn.metrics import f1_score

    if grid is None:
        grid = np.round(np.arange(0.05, 0.951, 0.01), 2)
    thresholds = np.full(Y.shape[1], 0.5, dtype=np.float32)
    for j in range(Y.shape[1]):
        y = Y[:, j]
        if y.sum() == 0:
            continue
        best_f1, best_t, best_dist = -1.0, 0.5, 9.0
        p = P[:, j]
        for t in grid:
            f1 = f1_score(y, (p >= t).astype(np.int8), zero_division=0)
            dist = abs(float(t) - 0.5)
            if f1 > best_f1 + 1e-12 or (abs(f1 - best_f1) <= 1e-12 and dist < best_dist):
                best_f1, best_t, best_dist = float(f1), float(t), dist
        thresholds[j] = best_t
    return thresholds


def binary_entropy(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return -(p * np.log(p) + (1 - p) * np.log(1 - p))


def sigmoid_np(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40, 40)))


def ece_score(Y: np.ndarray, P: np.ndarray, n_bins: int = 15) -> float:
    y = Y.ravel().astype(np.float64)
    p = P.ravel().astype(np.float64)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece, n = 0.0, len(y)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (p >= lo) & (p < hi if i < n_bins - 1 else p <= hi)
        if m.sum() == 0:
            continue
        ece += (m.sum() / n) * abs(y[m].mean() - p[m].mean())
    return float(ece)


def fit_temperatures(logits: np.ndarray, Y: np.ndarray, bounds=(0.2, 5.0)) -> float:
    """Single scalar temperature per model, fitted by dev log loss."""
    from scipy.optimize import minimize_scalar

    z = logits.astype(np.float64)

    def nll(log_t):
        T = float(np.exp(log_t))
        p = sigmoid_np(z / T)
        p = np.clip(p, 1e-7, 1 - 1e-7)
        return float(-(Y * np.log(p) + (1 - Y) * np.log(1 - p)).mean())

    res = minimize_scalar(nll, bounds=(np.log(bounds[0]), np.log(bounds[1])), method="bounded")
    return float(np.exp(res.x))


def fit_platt(z: np.ndarray, Y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-label Platt scaling: sigmoid(a*z + b), fitted by dev log loss."""
    from scipy.optimize import minimize

    n_labels = Y.shape[1]
    a_out = np.ones(n_labels, dtype=np.float64)
    b_out = np.zeros(n_labels, dtype=np.float64)

    def nll(params, zj, yj):
        a, b = params
        p = sigmoid_np(a * zj + b)
        p = np.clip(p, 1e-7, 1 - 1e-7)
        # weak L2 keeps rare-label fits finite
        return float(-(yj * np.log(p) + (1 - yj) * np.log(1 - p)).mean() + 1e-4 * (a - 1.0) ** 2)

    for j in range(n_labels):
        if Y[:, j].sum() == 0:
            continue
        res = minimize(nll, x0=np.array([1.0, 0.0]), args=(z[:, j], Y[:, j]), method="L-BFGS-B",
                       bounds=[(0.05, 8.0), (-6.0, 6.0)])
        a_out[j], b_out[j] = res.x
    return a_out, b_out


def apply_platt(z: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return sigmoid_np(z * a[None, :] + b[None, :])


def compute_metrics(Y: np.ndarray, P: np.ndarray, thresholds: np.ndarray | float = 0.5) -> dict:
    from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score

    P = np.clip(np.asarray(P, dtype=np.float64), 1e-7, 1 - 1e-7)
    if np.isscalar(thresholds):
        thresholds = np.full(Y.shape[1], float(thresholds))
    pred = (P >= np.asarray(thresholds)[None, :]).astype(np.int8)
    y_int = Y.astype(np.int8)
    per_label = []
    aps = []
    for j in range(Y.shape[1]):
        support = int(y_int[:, j].sum())
        ap = float(average_precision_score(y_int[:, j], P[:, j])) if support > 0 else 0.0
        aps.append(ap)
        per_label.append({
            "f1": float(f1_score(y_int[:, j], pred[:, j], zero_division=0)),
            "precision": float(precision_score(y_int[:, j], pred[:, j], zero_division=0)),
            "recall": float(recall_score(y_int[:, j], pred[:, j], zero_division=0)),
            "support": support,
            "threshold": float(np.asarray(thresholds)[j]),
            "average_precision": ap,
        })
    return {
        "macro_f1": float(f1_score(y_int, pred, average="macro", zero_division=0)),
        "micro_f1": float(f1_score(y_int, pred, average="micro", zero_division=0)),
        "weighted_f1": float(f1_score(y_int, pred, average="weighted", zero_division=0)),
        "samples_f1": float(f1_score(y_int, pred, average="samples", zero_division=0)),
        "macro_precision": float(precision_score(y_int, pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_int, pred, average="macro", zero_division=0)),
        "macro_ap": float(np.mean(aps)),
        "subset_accuracy": float(np.all(pred == y_int, axis=1).mean()),
        "hamming_loss": float((pred != y_int).mean()),
        "ece": ece_score(Y, P),
        "brier": float(np.mean((P - Y) ** 2)),
        "avg_labels_predicted": float(pred.sum(axis=1).mean()),
        "avg_labels_gold": float(y_int.sum(axis=1).mean()),
        "per_label": per_label,
    }


def bootstrap_macro_f1(Y, P, thresholds, n_boot=300, seed=7):
    from sklearn.metrics import f1_score

    rng = np.random.default_rng(seed)
    pred = (P >= np.asarray(thresholds)[None, :]).astype(np.int8)
    y_int = Y.astype(np.int8)
    vals = []
    n = len(Y)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        # macro F1 over labels present in this bootstrap sample
        present = y_int[idx].sum(axis=0) > 0
        f1 = f1_score(y_int[idx][:, present], pred[idx][:, present], average="macro", zero_division=0)
        vals.append(f1)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def save_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
