"""Deterministic feature extraction used by the from-scratch Halo-Nano model."""

from __future__ import annotations

import re
import zlib
from typing import Iterable

import numpy as np

TOKEN_RE = re.compile(r"[a-z0-9']+|[!?]+|[^\x00-\x7F]")
WORD_RE = re.compile(r"[a-z']+")
NEGATIONS = {
    "not", "no", "never", "none", "nobody", "nothing", "neither", "nor",
    "cannot", "can't", "won't", "don't", "doesn't", "didn't", "isn't",
    "aren't", "wasn't", "weren't", "shouldn't", "wouldn't", "couldn't",
    "hardly", "barely", "without",
}
INTENSIFIERS = {
    "very", "so", "really", "extremely", "absolutely", "completely", "totally",
    "utterly", "literally", "incredibly", "unbelievably", "insanely", "super",
    "too", "most", "best", "worst", "never", "always", "hate", "love",
    "amazing", "awesome", "terrible", "horrible", "awful", "furious",
    "ecstatic", "thrilled", "devastated", "terrified", "disgusting", "pathetic",
    "wonderful", "fantastic", "brilliant", "perfect", "ridiculous", "unacceptable",
}
UNCERTAIN = {
    "maybe", "perhaps", "possibly", "probably", "might", "may", "could", "seem",
    "seems", "guess", "wonder", "unsure", "unclear", "confused", "dunno",
    "think", "hope", "suppose", "apparently", "somehow",
}
CERTAIN = {
    "definitely", "certainly", "clearly", "obviously", "surely", "know",
    "sure", "must", "always", "never", "undeniable", "fact",
}
SOCIAL = {
    "everyone", "people", "public", "embarrassed", "ashamed", "humiliated",
    "mocked", "laughed", "judged", "reputation", "exposed", "caught", "awkward",
}
NORM = {
    "should", "shouldn't", "wrong", "right", "fair", "unfair", "deserve",
    "deserves", "blame", "fault", "duty", "respect", "rude", "kind", "cruel",
    "betray", "betrayed", "lie", "lied", "cheat", "cheated", "steal", "stole",
    "hurt", "harm", "abuse", "promise", "trust", "loyal", "disloyal", "guilty",
    "innocent", "responsible", "accountable", "justice", "unjust",
}
GOAL = {
    "want", "need", "wish", "hope", "win", "won", "lose", "lost", "achieve",
    "deserve", "goal", "dream", "trying", "earned", "failed", "succeed",
    "succeeded", "my", "mine", "our", "save", "protect",
}


def _h(token: str, mask: int) -> int:
    return zlib.crc32(token.encode("utf-8")) & mask


def hash_features(text: str, n_buckets: int = 1 << 18) -> list[int]:
    """Return hashed word, bigram, and character n-gram indices.

    Hashing keeps the from-scratch model small and handles misspellings. Character
    n-grams widen coverage; bigrams preserve short local context.
    """
    mask = n_buckets - 1
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    low = text.lower().strip()
    tokens = TOKEN_RE.findall(low)
    if not tokens:
        return [_h("<empty>", mask)]
    if len(tokens) > 80:
        tokens = tokens[:80]
    feats: list[int] = []
    prev_word = None
    for tok in tokens:
        feats.append(_h("w:" + tok, mask))
        is_word = bool(WORD_RE.fullmatch(tok))
        if is_word:
            if prev_word is not None:
                feats.append(_h("b:" + prev_word + "_" + tok, mask))
            prev_word = tok
            if len(tok) >= 4:
                padded = "^" + tok + "$"
                for n in (3, 4):
                    for i in range(0, len(padded) - n + 1):
                        feats.append(_h("c:" + padded[i:i + n], mask))
        else:
            prev_word = None
    # Small set of style tokens. Repeated tokens keep emphasis.
    letters = [c for c in text if c.isalpha()]
    caps = [c for c in letters if c.isupper()]
    if letters and len(caps) / len(letters) > 0.30 and len(letters) > 3:
        feats.append(_h("<caps>", mask))
    for ch in "!?":
        n = min(3, text.count(ch))
        for _ in range(n):
            feats.append(_h(f"<{ch}>", mask))
    if "\n" in text:
        feats.append(_h("<multi_sent>", mask))
    return feats


def extract_style(text: str) -> dict:
    """Transparent surface cues used to modulate intensity and appraisal."""
    text = (text or "").strip()
    low = text.lower()
    words = WORD_RE.findall(low)
    tokens = TOKEN_RE.findall(low)
    n_words = max(1, len(words))
    letters = [c for c in text if c.isalpha()]
    caps_ratio = (sum(c.isupper() for c in letters) / len(letters)) if letters else 0.0
    n_excl = min(4, text.count("!"))
    n_quest = min(3, text.count("?"))
    n_int = sum(1 for t in tokens if t in INTENSIFIERS)
    n_neg = sum(1 for t in tokens if t in NEGATIONS)
    n_unc = sum(1 for t in tokens if t in UNCERTAIN)
    n_cert = sum(1 for t in tokens if t in CERTAIN)
    n_social = sum(1 for t in tokens if t in SOCIAL)
    n_norm = sum(1 for t in tokens if t in NORM)
    n_goal = sum(1 for t in tokens if t in GOAL)
    n_emoji = sum(1 for c in text if ord(c) > 0x2600 and not c.isalpha())
    n_emoji = min(4, n_emoji)
    n_you = sum(1 for t in tokens if t in {"you", "your", "you're", "u", "ya"})
    n_i = sum(1 for t in tokens if t in {"i", "me", "my", "mine", "i'm", "im", "myself"})
    n_they = sum(1 for t in tokens if t in {"they", "them", "their", "he", "she", "him", "her"})
    allcaps_words = sum(1 for w in WORD_RE.findall(text) if len(w) >= 3 and w.isupper())
    allcaps_words = min(4, allcaps_words)
    elongation = len(re.findall(r"([a-z])\1{2,}", low))
    intens_score = (
        0.20 * min(1.0, n_excl / 2)
        + 0.22 * min(1.0, (n_int * 1.0 + n_emoji * 0.6 + elongation * 0.5) / 4)
        + 0.20 * min(1.0, allcaps_words / 3)
        + 0.14 * min(1.0, caps_ratio / 0.5)
        + 0.12 * min(1.0, n_emoji / 3)
        + 0.12 * min(1.0, (n_words > 0 and text.count("...") > 0 or "??" in text or "!!" in text))
    )
    return {
        "words": len(words),
        "chars": len(text),
        "exclamations": n_excl,
        "questions": n_quest,
        "intensifiers": n_int,
        "negations": n_neg,
        "uncertainty_cues": n_unc,
        "certainty_cues": n_cert,
        "social_cues": n_social,
        "norm_cues": n_norm,
        "goal_cues": n_goal,
        "emoji": n_emoji,
        "you_refs": n_you,
        "i_refs": n_i,
        "they_refs": n_they,
        "caps_ratio": round(caps_ratio, 3),
        "allcaps_words": allcaps_words,
        "intensity_cue": round(float(np.clip(intens_score, 0.0, 1.0)), 3),
    }


def make_bag(feature_lists: Iterable[list[int]]):
    """Flatten feature lists into EmbeddingBag inputs (indices, offsets)."""
    import torch

    offsets = [0]
    flat: list[int] = []
    for feats in feature_lists:
        flat.extend(feats)
        offsets.append(len(flat))
    offsets_t = torch.tensor(offsets[:-1], dtype=torch.long)
    if not flat:
        flat = [0]
        offsets_t = torch.zeros(len(feature_lists), dtype=torch.long)
    return torch.tensor(flat, dtype=torch.long), offsets_t
