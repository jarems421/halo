"""Evaluate the open-source SamLowe/roberta-base-go_emotions checkpoint as a third base component.

This is NOT a from-scratch Halo model. It is an MIT-licensed open checkpoint used as
an ensemble anchor and disclosed in the model card. Logits are saved for the frozen
GoEmotions dev and test splits; ensemble weights and calibration are re-tuned on dev.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from halo.taxonomy import LABELS, N_LABELS
from training.common import compute_metrics, read_goemotions, save_json, sigmoid_np

OUT = ROOT / "models"
ROBERTA_DIR = OUT / "roberta_goemotions"
SOURCE = "SamLowe/roberta-base-go_emotions"


@torch.inference_mode()
def encode_logits(model, tokenizer, texts, batch_size=32, max_length=96):
    n = len(texts)
    order = np.argsort([len(t) for t in texts], kind="stable")
    out = np.zeros((n, N_LABELS), dtype=np.float32)
    for s in range(0, n, batch_size):
        idx = order[s:s + batch_size]
        batch = [texts[int(i)] for i in idx]
        enc = tokenizer(batch, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
        out[idx] = model(**enc).logits.numpy().astype(np.float32)
    return out.astype(np.float64)


def main():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(2)
    t0 = time.time()
    dev_texts, Ydev = read_goemotions("dev")
    test_texts, Ytest = read_goemotions("test")

    print("[roberta] loading", SOURCE, flush=True)
    tokenizer = AutoTokenizer.from_pretrained(SOURCE)
    model = AutoModelForSequenceClassification.from_pretrained(SOURCE)
    model.eval()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    label2id = {v: k for k, v in id2label.items()}
    print("[roberta] label order:", [id2label[i] for i in range(N_LABELS)], flush=True)
    missing = [l for l in LABELS if l not in label2id]
    if missing:
        raise RuntimeError(f"label mismatch: {missing}")
    order = [int(label2id[l]) for l in LABELS]

    # Save a local copy so the runtime works offline.
    if not (ROBERTA_DIR / "config.json").exists():
        print("[roberta] saving local copy to", ROBERTA_DIR, flush=True)
        model.save_pretrained(ROBERTA_DIR)
        tokenizer.save_pretrained(ROBERTA_DIR)

    def remap(raw):
        return raw[:, order]

    t = time.time()
    raw_dev = encode_logits(model, tokenizer, dev_texts)
    z_dev = remap(raw_dev)
    print(f"[roberta] dev {len(dev_texts)} texts in {time.time() - t:.1f}s", flush=True)
    t = time.time()
    raw_test = encode_logits(model, tokenizer, test_texts)
    z_test = remap(raw_test)
    print(f"[roberta] test {len(test_texts)} texts in {time.time() - t:.1f}s", flush=True)
    np.save(OUT / "roberta_dev_logits.npy", z_dev.astype(np.float32))
    np.save(OUT / "roberta_test_logits.npy", z_test.astype(np.float32))

    p05 = sigmoid_np(z_test)
    # The checkpoint's own recommended thresholds are label-specific; we report
    # the plain 0.5 result and a dev-tuned threshold variant.
    m05 = compute_metrics(Ytest, p05, 0.5)
    from training.common import tune_thresholds
    th = tune_thresholds(Ydev, sigmoid_np(z_dev))
    mt = compute_metrics(Ytest, p05, th)
    print(f"[roberta] raw test macro-F1@0.5 {m05['macro_f1']:.4f}; dev-tuned thresholds {mt['macro_f1']:.4f}; macro-AP {m05['macro_ap']:.4f}", flush=True)
    save_json(OUT / "roberta_component_raw.json", {
        "source": SOURCE, "license": "MIT (per model card)", "note": "Open pretrained component; not trained by this project.",
        "n_dev": len(dev_texts), "n_test": len(test_texts),
        "test_macro_f1_at_05": m05["macro_f1"], "test_macro_f1_dev_tuned_thresholds": mt["macro_f1"],
        "test_macro_ap": m05["macro_ap"], "test_ece": m05["ece"],
        "dev_macro_f1_at_05": compute_metrics(Ydev, sigmoid_np(z_dev), 0.5)["macro_f1"],
        "dev_thresholds": [float(x) for x in th],
        "latency_sec": round(time.time() - t0, 1),
    })
    print(f"[roberta] done in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
