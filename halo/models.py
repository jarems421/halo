"""Neural architectures and the shared MiniLM text encoder for Halo."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
MINILM_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MINILM_DIR = ROOT / "models" / "minilm"


def set_cpu_threads(n: int | None = None):
    n = n or min(2, os.cpu_count() or 1)
    torch.set_num_threads(n)
    return n


class HashedNgramNet(nn.Module):
    """From-scratch hashed n-gram neural classifier (Halo-Nano)."""

    def __init__(self, n_buckets=1 << 18, dim=128, hidden=256, n_labels=28, dropout=0.25):
        super().__init__()
        self.n_buckets = n_buckets
        self.dim = dim
        self.bag = nn.EmbeddingBag(n_buckets, dim, mode="mean")
        nn.init.normal_(self.bag.weight, mean=0.0, std=0.02)
        self.norm = nn.LayerNorm(dim)
        self.fc1 = nn.Linear(dim, hidden)
        self.drop = nn.Dropout(dropout)
        self.fc2 = nn.Linear(hidden, n_labels)

    def forward(self, indices, offsets):
        x = self.bag(indices, offsets)
        x = self.norm(x)
        x = F.gelu(self.fc1(self.drop(x)))
        return self.fc2(self.drop(x))


class EmbeddingMLP(nn.Module):
    """MLP head over frozen MiniLM sentence embeddings."""

    def __init__(self, in_dim=384, hidden=384, out_dim=28, dropout=0.25):
        super().__init__()
        self.fc1 = nn.Linear(in_dim, hidden)
        self.norm = nn.LayerNorm(hidden)
        self.drop1 = nn.Dropout(dropout)
        self.fc2 = nn.Linear(hidden, out_dim)

    def forward(self, x):
        x = F.gelu(self.norm(self.fc1(self.drop1(x))))
        return self.fc2(x)


class ScalarMLP(nn.Module):
    """Single bounded output head over frozen embeddings."""

    def __init__(self, in_dim=384, hidden=256, dropout=0.25):
        super().__init__()
        self.fc1 = nn.Linear(in_dim, hidden)
        self.norm = nn.LayerNorm(hidden)
        self.drop1 = nn.Dropout(dropout)
        self.fc2 = nn.Linear(hidden, 1)

    def forward(self, x):
        x = F.gelu(self.norm(self.fc1(self.drop1(x))))
        return self.fc2(x).squeeze(-1)


class TextEncoder:
    """Frozen MiniLM encoder with mean pooling, L2 normalization, and caching."""

    def __init__(self, prefer_local=True, save_to_local=True):
        from transformers import AutoModel, AutoTokenizer

        set_cpu_threads()
        self.name = MINILM_NAME
        self.local_dir = MINILM_DIR
        self.save_to_local = save_to_local
        if prefer_local and (self.local_dir / "config.json").exists():
            source = str(self.local_dir)
            self.is_local = True
        else:
            source = MINILM_NAME
            self.is_local = False
        self.tokenizer = AutoTokenizer.from_pretrained(source)
        self.model = AutoModel.from_pretrained(source)
        self.model.eval()
        if not self.is_local and self.save_to_local:
            try:
                self.local_dir.mkdir(parents=True, exist_ok=True)
                self.model.save_pretrained(self.local_dir)
                self.tokenizer.save_pretrained(self.local_dir)
                self.is_local = True
            except Exception as exc:  # pragma: no cover - disk/network edge
                print(f"[halo] could not save local MiniLM copy: {exc}")
        self.hidden = int(self.model.config.hidden_size)

    @torch.inference_mode()
    def encode(
        self,
        texts,
        batch_size: int = 96,
        max_length: int = 64,
        sort_by_length: bool = True,
    ) -> np.ndarray:
        texts = [("" if t is None else str(t)) for t in (texts or [])]
        n = len(texts)
        if n == 0:
            return np.zeros((0, self.hidden), dtype=np.float32)
        order = np.argsort([len(t) for t in texts], kind="stable") if sort_by_length else np.arange(n)
        out = np.zeros((n, self.hidden), dtype=np.float32)
        for start in range(0, n, batch_size):
            idx = order[start:start + batch_size]
            batch = [texts[int(i)] for i in idx]
            enc = self.tokenizer(
                batch, padding=True, truncation=True, max_length=max_length,
                return_tensors="pt",
            )
            hidden = self.model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
            pooled = F.normalize(pooled, p=2, dim=1)
            out[idx] = pooled.cpu().numpy().astype(np.float32)
        return out
