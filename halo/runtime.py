"""Halo runtime: loads trained artifacts and exposes typed emotion judgments."""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

import numpy as np
import torch

from halo.features import extract_style, hash_features, make_bag
from halo.models import EmbeddingMLP, HashedNgramNet, ScalarMLP, TextEncoder, set_cpu_threads
from halo.personas import PRESET_BY_ID
from halo.simulator import (
    build_appraisal, event_appraisal_prior, extract_object, get_role, initial_state,
    lens_salience, normalize_persona, normalize_setting, sequence_scores,
    simulate_person, summarize_sequence,
)
from halo.taxonomy import (
    ACTION_TENDENCIES, AMBIGUOUS, EMOTION_BLURB, EMOTION_VAD, LABEL_INDEX,
    LABELS, LENSES, N_LABELS, NEGATIVE, NEUTRAL, POSITIVE,
)

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
VERSION = "0.1.0"
INTENSITY_EMOTIONS = ["anger", "fear", "joy", "sadness"]

EVIDENCE_LEXICON = {
    "admiration": ["amazing", "inspiring", "admire", "incredible", "legend", "hero", "brilliant", "respect"],
    "amusement": ["lol", "lmao", "haha", "funny", "hilarious", "joke", "xd", "😂", "🤣"],
    "anger": ["angry", "furious", "pissed", "rage", "hate", "mad", "wtf", "fuck", "outraged"],
    "annoyance": ["annoying", "irritating", "seriously", "again", "stop", "ugh", "ridiculous"],
    "approval": ["agree", "yes", "exactly", "well done", "good job", "approved", "fair enough"],
    "caring": ["hope you", "take care", "are you okay", "here for you", "worried about you", "stay safe"],
    "confusion": ["confused", "what?", "doesn't make sense", "unclear", "huh", "how is that"],
    "curiosity": ["curious", "wonder", "how does", "what if", "tell me more", "why is"],
    "desire": ["want", "wish i", "need that", "i'd love", "craving", "dream of"],
    "disappointment": ["disappointed", "let down", "expected more", "sadly", "unfortunately", "shame"],
    "disapproval": ["wrong", "unacceptable", "shouldn't", "bad idea", "immoral", "rude", "disgusting behavior"],
    "disgust": ["disgusting", "gross", "sickening", "revolting", "vile", "eww", "🤮"],
    "embarrassment": ["embarrassed", "awkward", "cringe", "mortified", "oops", "my face"],
    "excitement": ["can't wait", "let's go", "hyped", "pumped", "so excited", "woo", "🔥"],
    "fear": ["afraid", "scared", "terrified", "frightened", "panic", "horrifying"],
    "gratitude": ["thanks", "thank you", "grateful", "appreciate", "means a lot", "thankful"],
    "grief": ["died", "passed away", "lost him", "lost her", "funeral", "gone forever", "miss you"],
    "joy": ["happy", "joy", "delighted", "wonderful", "yay", "best day", "so glad", "😊", "❤"],
    "love": ["love", "adore", "my heart", "soulmate", "cherish", "sweetheart"],
    "nervousness": ["nervous", "anxious", "worried", "butterflies", "dreading", "what if"],
    "optimism": ["hope", "looking forward", "can't wait for", "will work", "better days", "optimistic"],
    "pride": ["proud", "nailed it", "accomplished", "earned it", "my achievement", "we did it"],
    "realization": ["realized", "just understood", "now i see", "turns out", "it hit me", "oh wow"],
    "relief": ["relieved", "finally over", "thank god", "breathe", "weight lifted", "phew"],
    "remorse": ["my fault", "i'm sorry", "i apologize", "i regret", "i shouldn't have", "my mistake", "i feel awful"],
    "sadness": ["sad", "heartbroken", "depressed", "crying", "miss", "lonely", "devastated", "😢"],
    "surprise": ["wow", "whoa", "no way", "unexpected", "shocked", "can't believe", "what?!"],
}


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _r(x, nd=4):
    return round(float(x), nd)


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))


def _surface_cues(text, style):
    low = (text or "").lower()
    cues = []
    for label, phrases in EVIDENCE_LEXICON.items():
        for phrase in phrases:
            if phrase.isalnum() and phrase.isascii():
                hit = re.search(r"\b" + re.escape(phrase) + r"\b", low) is not None
            else:
                hit = phrase in low
            if hit and phrase not in cues:
                cues.append(phrase)
    if "!!" in text:
        cues.append("!!")
    if "??" in text:
        cues.append("??")
    if style.get("allcaps_words", 0) > 0 and style.get("caps_ratio", 0) > 0.3:
        cues.append("ALL CAPS")
    return cues[:8]


class HaloRuntime:
    def __init__(self):
        set_cpu_threads()
        t0 = time.time()
        self.cfg = json.loads((MODELS / "emotion_config.json").read_text())
        # Core classifier heads
        self.nano = HashedNgramNet(n_labels=N_LABELS, **{k: self.cfg["nano"][k] for k in ("n_buckets", "dim", "hidden", "dropout")})
        self.nano.load_state_dict(torch.load(MODELS / self.cfg["nano"]["file"], map_location="cpu", weights_only=True)["state_dict"])
        self.nano.eval()
        self.mini = EmbeddingMLP(in_dim=384, hidden=self.cfg["mini"]["hidden"], out_dim=N_LABELS, dropout=self.cfg["mini"]["dropout"])
        self.mini.load_state_dict(torch.load(MODELS / self.cfg["mini"]["file"], map_location="cpu", weights_only=True)["state_dict"])
        self.mini.eval()
        self.n_buckets = int(self.cfg["nano"]["n_buckets"])
        weights = self.cfg.get("weights") or {
            "nano": self.cfg["weight_nano"], "mini": self.cfg["weight_mini"],
            "roberta": self.cfg.get("weight_roberta", 0.0),
        }
        temps = self.cfg.get("temperatures") or {
            "nano": self.cfg["temperature_nano"], "mini": self.cfg["temperature_mini"],
            "roberta": self.cfg.get("temperature_roberta", 1.0),
        }
        self.w_nano = float(weights.get("nano", 0.0))
        self.w_mini = float(weights.get("mini", 0.0))
        self.w_roberta = float(weights.get("roberta", 0.0))
        self.t_nano = float(temps["nano"])
        self.t_mini = float(temps["mini"])
        self.t_roberta = float(temps.get("roberta", 1.0))
        self.roberta = None
        self.rob_tokenizer = None
        self.rob_order = None
        self.rob_cache = {}
        self.rob_max_length = int(self.cfg.get("roberta", {}).get("max_length", 96))
        rob_dir = MODELS / self.cfg.get("roberta", {}).get("dir", "roberta_goemotions")
        if self.w_roberta > 0 and (rob_dir / "config.json").exists():
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            self.rob_tokenizer = AutoTokenizer.from_pretrained(str(rob_dir), local_files_only=True)
            self.roberta = AutoModelForSequenceClassification.from_pretrained(str(rob_dir), local_files_only=True).eval()
            label2id = {str(v).lower(): int(k) for k, v in self.roberta.config.id2label.items()}
            if all(l in label2id for l in LABELS):
                self.rob_order = [label2id[l] for l in LABELS]
            else:
                self.roberta = None
        self.thresholds = np.asarray(self.cfg["thresholds"], dtype=np.float64)
        self.platt_a = np.asarray(self.cfg["platt_a"], dtype=np.float64)
        self.platt_b = np.asarray(self.cfg["platt_b"], dtype=np.float64)

        # Shared encoder
        self.encoder = TextEncoder(prefer_local=True, save_to_local=True)

        # Auxiliary heads (optional if a training run has not completed)
        self.appraisal = None
        ap_path = MODELS / "appraisal_head.pt"
        if ap_path.exists():
            ckpt = torch.load(ap_path, map_location="cpu", weights_only=True)
            c = ckpt["config"]
            self.appraisal = EmbeddingMLP(in_dim=c["in_dim"], hidden=c["hidden"], out_dim=c["out_dim"], dropout=c["dropout"])
            self.appraisal.load_state_dict(ckpt["state_dict"])
            self.appraisal.eval()
        self.valence = None
        v_path = MODELS / "valence_head.pt"
        if v_path.exists():
            ckpt = torch.load(v_path, map_location="cpu", weights_only=True)
            c = ckpt["config"]
            self.valence = ScalarMLP(in_dim=c["in_dim"], hidden=c["hidden"], dropout=c["dropout"])
            self.valence.load_state_dict(ckpt["state_dict"])
            self.valence.eval()
        self.intensity = {}
        i_path = MODELS / "intensity_heads.pt"
        if i_path.exists():
            ckpt = torch.load(i_path, map_location="cpu", weights_only=True)
            c = ckpt["config"]
            for e, sd in ckpt["heads"].items():
                head = ScalarMLP(in_dim=c["in_dim"], hidden=c["hidden"], dropout=c["dropout"])
                head.load_state_dict(sd)
                head.eval()
                self.intensity[e] = head
        self.load_seconds = round(time.time() - t0, 2)

    # ------------------------------------------------------------------ inference primitives
    def _encode(self, texts):
        return self.encoder.encode(texts, batch_size=96, max_length=64)

    @torch.inference_mode()
    def _aux_outputs(self, embs):
        n = len(embs)
        x = torch.tensor(embs, dtype=torch.float32)
        appraisal_raw = None
        if self.appraisal is not None:
            appraisal_raw = _sigmoid(self.appraisal(x).numpy()).astype(np.float64)
        val_head = None
        if self.valence is not None:
            val_head = _sigmoid(self.valence(x).numpy()).astype(np.float64)
        sup = {}
        for e, head in self.intensity.items():
            sup[e] = _sigmoid(head(x).numpy()).astype(np.float64)
        return appraisal_raw, val_head, sup

    @torch.inference_mode()
    def _roberta_logits(self, texts):
        """Return temperature-scaled, label-ordered logits from the open RoBERTa component."""
        keys = [t.strip() for t in texts]
        if len(self.rob_cache) > 1024:
            self.rob_cache.clear()
        need = []
        for k in dict.fromkeys(keys):
            if k not in self.rob_cache:
                need.append(k)
        if need:
            order_idx = np.argsort([len(k) for k in need], kind="stable")
            for s in range(0, len(need), 24):
                idx = order_idx[s:s + 24]
                batch = [need[int(i)] or " " for i in idx]
                enc = self.rob_tokenizer(batch, padding=True, truncation=True, max_length=self.rob_max_length, return_tensors="pt")
                raw = self.roberta(**enc).logits.numpy().astype(np.float64)
                if self.rob_order is not None:
                    raw = raw[:, self.rob_order]
                for row, j in enumerate(idx):
                    self.rob_cache[need[int(j)]] = raw[row]
        return np.stack([self.rob_cache[k] for k in keys]).astype(np.float64) / self.t_roberta

    @torch.inference_mode()
    def read_many(self, texts):
        texts = [("" if t is None else str(t)) for t in texts]
        if not texts:
            return []
        embs = self._encode(texts)
        feats = [hash_features(t, self.n_buckets) for t in texts]
        nano_out = []
        for s in range(0, len(feats), 256):
            x, off = make_bag(feats[s:s + 256])
            nano_out.append(self.nano(x, off).numpy())
        z_nano = np.concatenate(nano_out).astype(np.float64) / self.t_nano
        z_mini = self.mini(torch.tensor(embs, dtype=torch.float32)).numpy().astype(np.float64) / self.t_mini
        z = self.w_nano * z_nano + self.w_mini * z_mini
        if self.roberta is not None and self.w_roberta > 0:
            z = z + self.w_roberta * self._roberta_logits(texts)
        P = _sigmoid(z * self.platt_a[None, :] + self.platt_b[None, :])
        appraisal_raw, val_head, sup = self._aux_outputs(embs)
        bases = []
        for i, text in enumerate(texts):
            sup_i = {e: float(sup[e][i]) for e in sup}
            bases.append(self._make_base(
                text, P[i], extract_style(text), embs[i],
                appraisal_raw[i] if appraisal_raw is not None else None,
                float(val_head[i]) if val_head is not None else None, sup_i,
            ))
        return bases

    def _make_base(self, text, probs, style, emb, appraisal_raw, val_head, sup_i):
        probs = np.asarray(probs, dtype=np.float64)
        order = [int(i) for i in np.argsort(-probs)]
        dominant = LABELS[order[0]]
        dominant_prob = float(probs[order[0]])
        detected = [LABELS[j] for j in order if probs[j] >= self.thresholds[j]]
        top = []
        for j in order[:8]:
            label = LABELS[j]
            vad = EMOTION_VAD[label]
            top.append({
                "label": label, "probability": _r(probs[j]), "percent": int(round(float(probs[j]) * 100)),
                "detected": bool(probs[j] >= self.thresholds[j]), "blurb": EMOTION_BLURB[label],
                "action": ACTION_TENDENCIES[label], "is_positive": label in POSITIVE,
                "is_negative": label in NEGATIVE, "valence": int(round(vad["v"] * 100)),
                "arousal": int(round(vad["a"] * 100)), "dominance": int(round(vad["d"] * 100)),
            })
        # Core affect from probabilities, with a modest supervised-valence blend.
        wsum = float(probs.sum()) or 1.0
        v = sum(float(probs[i]) * EMOTION_VAD[l]["v"] for i, l in enumerate(LABELS)) / wsum
        a = sum(float(probs[i]) * EMOTION_VAD[l]["a"] for i, l in enumerate(LABELS)) / wsum
        d = sum(float(probs[i]) * EMOTION_VAD[l]["d"] for i, l in enumerate(LABELS)) / wsum
        non_neutral = float(sum(probs[i] for i, l in enumerate(LABELS) if l != "neutral"))
        if val_head is not None and non_neutral > 0.25:
            v = 0.75 * v + 0.25 * (2.0 * val_head - 1.0)
        cue = float(style.get("intensity_cue", 0.0))
        a = _clamp(a * (0.88 + 0.24 * cue), -1.0, 1.0)
        v = _clamp(v, -1.0, 1.0)
        d = _clamp(d, -1.0, 1.0)
        pos_mass = _clamp(sum(float(probs[i]) for i, l in enumerate(LABELS) if l in POSITIVE), 0.0, 1.0)
        neg_mass = _clamp(sum(float(probs[i]) for i, l in enumerate(LABELS) if l in NEGATIVE), 0.0, 1.0)
        sum_m = pos_mass + neg_mass
        amb = (2.0 * min(pos_mass, neg_mass) / sum_m) if sum_m > 0.02 else 0.0
        mixed = bool(amb >= 0.34 and min(pos_mass, neg_mass) >= 0.10)
        pnorm = probs / max(1e-9, float(probs.sum()))
        entropy = float(-sum(p * np.log(max(p, 1e-12)) for p in pnorm) / np.log(N_LABELS))
        alternatives = [{"label": LABELS[j], "probability": _r(probs[j])} for j in order[1:4]]
        return {
            "text": text, "probs": probs, "thresholds": self.thresholds.copy(), "emb": emb,
            "top": top, "detected": detected, "dominant": dominant, "dominant_probability": dominant_prob,
            "core_affect": {"valence": int(round(v * 100)), "arousal": int(round(a * 100)), "dominance": int(round(d * 100))},
            "positive_mass": _r(pos_mass), "negative_mass": _r(neg_mass), "ambivalence": _r(amb), "mixed": mixed,
            "uncertainty": _r(_clamp(entropy, 0.0, 1.0)), "alternatives": alternatives,
            "surface_cues": _surface_cues(text, style), "style": style,
            "valence_head": _r(val_head) if val_head is not None else None,
            "appraisal_raw": appraisal_raw, "sup_intensity": sup_i,
        }

    def _public_text_read(self, base):
        return {
            "dominant": base["dominant"], "dominant_probability": _r(base["dominant_probability"]),
            "detected": base["detected"], "top": base["top"],
            "probabilities": {l: _r(base["probs"][i]) for i, l in enumerate(LABELS)},
            "thresholds": {l: _r(self.thresholds[i]) for i, l in enumerate(LABELS)},
            "core_affect": base["core_affect"], "positive_mass": base["positive_mass"],
            "negative_mass": base["negative_mass"], "ambivalence": base["ambivalence"], "mixed": base["mixed"],
            "uncertainty": base["uncertainty"], "alternatives": base["alternatives"],
            "surface_cues": base["surface_cues"], "style": base["style"],
            "valence_head": base["valence_head"],
        }

    # ------------------------------------------------------------------ single analysis
    def analyze(self, text, persona=None, setting="casual", seconds_since_prev=0.0):
        t0 = time.perf_counter()
        pn = normalize_persona(persona)
        setting = normalize_setting(setting)
        text = (text or "").strip()
        base = self.read_many([text])[0]
        state = initial_state(pn, seconds_since_prev)
        mb = (state["mood_v"], state["mood_a"])
        sim = simulate_person(base, pn, setting, 0.0, state=state)
        appraisal = build_appraisal(base, pn, mb, lens_salience(pn["lens"]))
        obj = extract_object(text, base, pn)
        return {
            "model": f"Halo {VERSION}",
            "text": text,
            "text_read": self._public_text_read(base),
            "appraisal": appraisal,
            "object": obj,
            "person_response": sim["public"],
            "meta": {
                "latency_ms": int(round((time.perf_counter() - t0) * 1000)),
                "model_version": VERSION,
                "notes": "Estimates expressed and simulated emotion. No content filters or guardrails.",
            },
        }

    # ------------------------------------------------------------------ sequences / game loops / media
    def analyze_events(self, title, mode, setting, persona, events):
        t0 = time.perf_counter()
        pn = normalize_persona(persona)
        setting = normalize_setting(setting)
        mode = mode if mode in ("game", "content", "media") else "game"
        bases = self.read_many([e["text"] for e in events])
        state = None
        arc = []
        prev_t = 0.0
        has_abs_time = any("start" in e for e in events)
        t_cursor = 0.0
        for i, (ev, base) in enumerate(zip(events, bases)):
            if has_abs_time and "start" in ev:
                t = float(ev["start"])
                dt = (t - prev_t) if i > 0 else 0.0
                prev_t = t
            else:
                if i == 0:
                    t, dt = 0.0, 0.0
                else:
                    dt = max(0.0, float(ev.get("seconds", 8.0) or 0.0))
                    t = t_cursor + dt
                t_cursor = t
            # Game/content beats describe events, not speakers' expressed emotion.
            # A transparent goal-impact prior lets the person simulator respond to beats
            # the text classifier correctly reads as affect-neutral.
            prior = event_appraisal_prior(ev["text"]) if mode in ("game", "content", "media") else None
            sim = simulate_person(base, pn, setting, dt, state=state, event_prior=prior)
            state = sim["state"]
            raw = sim["raw"]
            person = sim["public"]
            scores = sequence_scores(raw["felt_intensities"], raw["ev"], raw["ea"])
            entry = {
                "index": i, "t": round(t, 2), "text": ev["text"], "tag": ev.get("tag", "") or "",
                "dominant": person["dominant"], "intensity": person["intensity"],
                "valence": int(round(raw["ev"] * 100)),
                "arousal": int(round(_clamp((raw["ea"] + 1.0) * 50.0, 0.0, 100.0))),
                "fun": scores["fun"], "tension": scores["tension"], "frustration": scores["frustration"],
                "satisfaction": scores["satisfaction"], "curiosity": scores["curiosity"],
                "mood_valence": person["mood_after"]["valence"], "mood_arousal": person["mood_after"]["arousal"],
                "expressed_intensity": person["expressed_intensity"],
                "reflective_stance": person["reflective"]["stance"],
                "top": [{"label": f["label"], "intensity": f["intensity"]} for f in person["felt"][:3]],
                "ambivalence": _r(raw["ambivalence_index"]),
            }
            if "start" in ev:
                entry["start"] = round(float(ev["start"]), 2)
                entry["end"] = round(float(ev.get("end", ev["start"])), 2)
            arc.append(entry)
        summary, peaks = summarize_sequence(arc, pn["name"], state, mode)
        if arc:
            summary["ending_mood"] = sim["public"]["mood_after"]
        lens = LENSES.get(pn["lens"], LENSES["descriptive"])
        return {
            "title": title or "Untitled sequence", "mode": mode,
            "persona": {"name": pn["name"], "role": get_role(pn), "lens": pn["lens"], "lens_label": lens["label"]},
            "arc": arc, "summary": summary, "peaks": peaks,
            "meta": {"latency_ms": int(round((time.perf_counter() - t0) * 1000)), "model_version": VERSION,
                     "events": len(events),
                     "event_cues_used": mode in ("game", "content", "media"),
                     "event_cues_note": "For game/content sequences, the synthetic-person layer blends hand-set goal-impact cues for the event itself; text_read probabilities are unchanged." if mode in ("game", "content", "media") else ""},
        }


_RUNTIME = None
_LOCK = threading.Lock()


def get_runtime():
    global _RUNTIME
    if _RUNTIME is None:
        with _LOCK:
            if _RUNTIME is None:
                _RUNTIME = HaloRuntime()
    return _RUNTIME
