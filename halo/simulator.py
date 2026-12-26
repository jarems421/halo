"""Theory-guided synthetic-person affect simulator for Halo.

This layer is a transparent simulation, not a validated model of any real
person. It follows pre-training hypotheses P1-P12 in docs/philosophy_hypotheses.md.
"""

from __future__ import annotations

import math
import re

import numpy as np

from halo.personas import (
    PRESET_BY_ID, RELATIONSHIP_IDS, SETTING_IDS, TRAIT_IDS,
)
from halo.taxonomy import (
    ACTION_TENDENCIES, APPRAISAL_DIMS, APPRAISAL_DISPLAY, EMOTION_BLURB,
    EMOTION_CHANNEL, EMOTION_VAD, LABEL_INDEX, LABELS, LENSES, MORAL_IDS,
    NEGATIVE, NEUTRAL, POSITIVE,
)

CAP = {l: l.capitalize() for l in LABELS}
CAP.update({c: c.capitalize() for c in MORAL_IDS})
ALL_LABELS = LABELS
NON_NEUTRAL = [l for l in LABELS if l != "neutral"]
APPRAISAL_INDEX = {d: i for i, d in enumerate(APPRAISAL_DIMS)}


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _r(x, nd=3):
    return round(float(x), nd)


def get_role(persona):
    preset = PRESET_BY_ID.get(persona.get("preset"))
    return preset["role"] if preset else "Custom profile"


def normalize_persona(persona) -> dict:
    persona = persona if isinstance(persona, dict) else {}
    preset = PRESET_BY_ID.get(persona.get("preset")) or PRESET_BY_ID["balanced"]
    traits = {}
    for k in TRAIT_IDS:
        raw = (persona.get("traits") or {}).get(k, preset["traits"][k])
        try:
            traits[k] = int(round(_clamp(float(raw), 0, 100)))
        except (TypeError, ValueError):
            traits[k] = preset["traits"][k]
    values = {}
    for k in MORAL_IDS:
        raw = (persona.get("values") or {}).get(k, preset["values"][k])
        try:
            values[k] = int(round(_clamp(float(raw), 0, 100)))
        except (TypeError, ValueError):
            values[k] = preset["values"][k]
    try:
        expr = int(round(_clamp(float(persona.get("expressiveness", preset["expressiveness"])), 0, 100)))
    except (TypeError, ValueError):
        expr = int(preset["expressiveness"])
    lens = persona.get("lens") if persona.get("lens") in LENSES else preset.get("lens", "descriptive")
    rel = persona.get("relationship") if persona.get("relationship") in RELATIONSHIP_IDS else preset.get("relationship", "stranger")
    name = str(persona.get("name") or preset["name"]).strip()[:40] or preset["name"]
    mood = None
    raw_mood = persona.get("mood")
    if isinstance(raw_mood, dict):
        try:
            mood = {
                "valence": int(round(_clamp(float(raw_mood["valence"]), -100, 100))),
                "arousal": int(round(_clamp(float(raw_mood["arousal"]), -100, 100))),
            }
        except (KeyError, TypeError, ValueError):
            mood = None
    return {
        "name": name, "preset": str(persona.get("preset") or preset["id"]),
        "role": get_role({"preset": persona.get("preset")}),
        "traits": traits, "values": values, "expressiveness": expr,
        "lens": lens, "relationship": rel, "mood": mood,
    }


def normalize_setting(setting) -> str:
    return setting if setting in SETTING_IDS else "casual"


def baseline_mood_raw(persona):
    """Trait-derived baseline mood in raw units (valence [-1,1], arousal [-1,1])."""
    t = persona["traits"]
    e, n, a, o = [(t[k] - 50) / 50.0 for k in ("extraversion", "neuroticism", "agreeableness", "openness")]
    v = _clamp(0.28 * e - 0.22 * n + 0.08 * a, -0.5, 0.5)
    ar = _clamp(0.20 * e + 0.10 * o, -0.4, 0.4)
    return float(v), float(ar)


def mood_label(v, a) -> str:
    """v and a are raw values in [-1, 1]."""
    if a >= 0.22:
        if v >= 0.18:
            return "energized"
        if v <= -0.18:
            return "tense"
        return "wired"
    if a <= -0.18:
        if v >= 0.18:
            return "content"
        if v <= -0.18:
            return "drained"
        return "calm"
    if v >= 0.18:
        return "brightening"
    if v <= -0.18:
        return "worn down"
    return "steady"


def initial_state(persona, seconds_since_prev=0.0):
    """Build or advance an internal mood state before an event."""
    b_v, b_a = baseline_mood_raw(persona)
    if persona.get("mood") is not None:
        m_v = persona["mood"]["valence"] / 100.0
        m_a = persona["mood"]["arousal"] / 100.0
    else:
        m_v, m_a = b_v, b_a
    dt = max(0.0, float(seconds_since_prev or 0.0))
    # ALMA / Marinier-Laird style decay toward baseline; time constants are design choices.
    decay_v = math.exp(-dt / 900.0)
    decay_a = math.exp(-dt / 420.0)
    m_v = b_v + (m_v - b_v) * decay_v
    m_a = b_a + (m_a - b_a) * decay_a
    return {"mood_v": m_v, "mood_a": m_a, "baseline_v": b_v, "baseline_a": b_a}


def lens_salience(lens_id):
    lens = LENSES.get(lens_id, LENSES["descriptive"])
    return {c: float(lens["salience"].get(c, 1.0)) for c in MORAL_IDS}


def value_strengths(persona):
    """Effective value strengths (0..115) after optional lens weighting."""
    lw = lens_salience(persona["lens"])
    return {c: _clamp((persona["values"][c] / 100.0) * lw[c], 0.0, 1.15) * 100.0 for c in MORAL_IDS}


# ----------------------------------------------------------------------------- multipliers

VALUE_AFFINITY = {
    "admiration": {"care": .30, "fairness": .25, "authority": .15, "liberty": .15, "loyalty": .15},
    "amusement": {"liberty": .40, "loyalty": .25, "care": .20, "fairness": .15},
    "anger": {"fairness": .40, "liberty": .25, "care": .20, "loyalty": .10, "authority": .05},
    "annoyance": {"liberty": .30, "fairness": .30, "authority": .15, "loyalty": .15, "sanctity": .10},
    "approval": {"fairness": .30, "care": .25, "authority": .30, "loyalty": .15},
    "caring": {"care": .65, "loyalty": .20, "fairness": .15},
    "confusion": {"liberty": .30, "fairness": .25, "authority": .20, "care": .25},
    "curiosity": {"liberty": .50, "fairness": .20, "care": .30},
    "desire": {"liberty": .40, "care": .30, "sanctity": .30},
    "disappointment": {"fairness": .30, "loyalty": .30, "care": .20, "authority": .20},
    "disapproval": {"fairness": .30, "authority": .25, "care": .20, "sanctity": .15, "loyalty": .10},
    "disgust": {"sanctity": .45, "care": .25, "authority": .15, "loyalty": .15},
    "embarrassment": {"authority": .30, "loyalty": .30, "sanctity": .20, "care": .20},
    "excitement": {"liberty": .45, "loyalty": .25, "care": .20, "fairness": .10},
    "fear": {"care": .30, "loyalty": .20, "authority": .15, "sanctity": .15, "liberty": .20},
    "gratitude": {"care": .35, "loyalty": .30, "fairness": .20, "authority": .15},
    "grief": {"care": .35, "loyalty": .40, "sanctity": .15, "liberty": .10},
    "joy": {"liberty": .35, "care": .25, "loyalty": .25, "fairness": .15},
    "love": {"care": .40, "loyalty": .35, "liberty": .15, "sanctity": .10},
    "nervousness": {"care": .30, "authority": .20, "loyalty": .15, "liberty": .20, "sanctity": .15},
    "optimism": {"liberty": .35, "care": .25, "fairness": .25, "loyalty": .15},
    "pride": {"fairness": .25, "authority": .20, "loyalty": .25, "liberty": .20, "care": .10},
    "realization": {"liberty": .30, "fairness": .25, "care": .25, "sanctity": .20},
    "relief": {"care": .30, "liberty": .30, "loyalty": .20, "sanctity": .20},
    "remorse": {"care": .35, "fairness": .25, "loyalty": .20, "authority": .10, "sanctity": .10},
    "sadness": {"care": .30, "loyalty": .35, "liberty": .15, "fairness": .20},
    "surprise": {"liberty": .40, "care": .20, "fairness": .20, "sanctity": .20},
    "neutral": {},
}

RELATIONSHIP_OVERRIDES = {
    "close": {"caring": 1.18, "gratitude": 1.10, "love": 1.20, "joy": 1.08, "excitement": 1.06, "relief": 1.08,
              "approval": 1.08, "admiration": 1.08, "amusement": 1.08, "fear": 1.12, "nervousness": 1.12,
              "sadness": 1.12, "grief": 1.15, "remorse": 1.18, "embarrassment": 1.15, "anger": 0.82,
              "annoyance": 0.85, "disgust": 0.72, "disapproval": 0.90},
    "ally": {"caring": 1.10, "gratitude": 1.10, "love": 1.08, "joy": 1.08, "excitement": 1.06, "relief": 1.05,
             "fear": 1.08, "sadness": 1.08, "remorse": 1.10, "anger": 0.90, "annoyance": 0.90, "disgust": 0.80,
             "disapproval": 0.92},
    "rival": {"anger": 1.28, "annoyance": 1.25, "disapproval": 1.15, "disgust": 1.20, "pride": 1.10, "fear": 1.10,
              "nervousness": 1.10, "caring": 0.72, "love": 0.65, "gratitude": 0.70, "remorse": 0.75, "admiration": 0.80,
              "approval": 0.85, "joy": 0.90, "excitement": 0.92, "amusement": 1.05, "embarrassment": 0.85},
    "disliked": {"anger": 1.35, "annoyance": 1.30, "disapproval": 1.25, "disgust": 1.35, "fear": 1.15,
                 "nervousness": 1.15, "caring": 0.60, "love": 0.55, "gratitude": 0.60, "remorse": 0.70,
                 "admiration": 0.65, "approval": 0.70, "joy": 0.85, "excitement": 0.85, "amusement": 1.12},
    "self": {"pride": 1.30, "remorse": 1.32, "embarrassment": 1.30, "fear": 1.08, "nervousness": 1.08,
             "caring": 0.90, "gratitude": 0.95, "anger": 0.80, "annoyance": 0.85, "disgust": 0.78,
             "disapproval": 0.70, "admiration": 0.85, "approval": 0.90},
    "stranger": {},
}

DISPLAY_RULES = {
    "private": {},
    "casual": {"amusement": 1.05, "caring": 1.05, "gratitude": 1.05, "anger": 0.95},
    "public": {"anger": 0.55, "annoyance": 0.65, "disgust": 0.45, "grief": 0.55, "sadness": 0.70,
               "fear": 0.55, "nervousness": 0.65, "embarrassment": 0.80, "excitement": 0.88,
               "pride": 0.82, "amusement": 0.90, "love": 0.85, "caring": 0.90},
    "work": {"anger": 0.45, "annoyance": 0.60, "disgust": 0.45, "grief": 0.50, "sadness": 0.68,
             "fear": 0.65, "nervousness": 0.70, "embarrassment": 0.85, "excitement": 0.72,
             "amusement": 0.82, "pride": 0.78, "love": 0.65, "caring": 1.05, "approval": 1.08,
             "optimism": 1.03},
    "competitive": {"pride": 1.14, "excitement": 1.10, "anger": 1.08, "annoyance": 1.05,
                    "disappointment": 1.05, "grief": 0.80, "embarrassment": 0.86, "fear": 0.92,
                    "sadness": 0.90, "caring": 0.92, "love": 0.90},
}

HARM_LABELS = {"anger", "annoyance", "disapproval", "disgust"}
CONFLICT_VALUES = {
    "anger": ["care", "loyalty", "authority", "sanctity"],
    "annoyance": ["care", "loyalty", "authority"],
    "disapproval": ["care", "loyalty", "liberty"],
    "disgust": ["care", "loyalty", "liberty"],
}
SCHADENFREUDE_CUES = [
    "suffer", "humiliat", "loser", "deserve it", "karma", "owned", "rekt", "their fault",
    "serves them right", "got what they deserved", "cry about it", "skill issue",
]

# Transparent event-significance cues for game/content sequences. GoEmotions reads
# *expressed* emotion in an utterance; a gameplay beat ("the loot chest only gives
# common gear") expresses none, yet it matters to the player's concerns. These
# hand-set cues give the synthetic-person layer a goal-impact prior for beats.
# They never alter text_read probabilities and are not used for single-text analysis.
EVENT_CUES = {
    "pride": [("land the final hit", .85), ("final hit", .80), ("boss falls", .80), ("you win", .72),
              ("win a round", .65), ("extract with", .72), ("revive your teammate", .58), ("rank up", .85),
              ("victory", .85), ("nailed", .80), ("saved the", .65), ("passed", .60), ("perfect run", .80),
              ("your best", .55), ("loves your new display", .50), ("votes to save", .60),
              ("save the lighthouse", .55), ("fixes the old lamp", .65), ("climbs the tower", .60),
              ("prove it still matters", .50), ("smiles through tears", .45)],
    "excitement": [("rare blueprint", .80), ("rare", .52), ("clutch", .80), ("final hit", .62), ("boss", .42),
                   ("win", .55), ("extract", .50), ("new display", .42), ("first customer", .45),
                   ("combo", .55), ("power-up", .60), ("level up", .75)],
    "relief": [("extract", .70), ("revive", .50), ("win", .52), ("finally", .34), ("clear", .45),
               ("safe", .60), ("passed", .55), ("came back clear", .75), ("fixed", .45),
               ("votes to save", .65), ("save the lighthouse", .60), ("answers with a flare", .65),
               ("beam cuts through", .50), ("fixes the old lamp", .55), ("finally having a baby", .60)],
    "joy": [("loves your", .70), ("first customer", .55), ("gift", .52), ("rare ingredient", .52),
            ("tea", .42), ("regulars", .50), ("returns to show", .65), ("happy", .75), ("smile", .48),
            ("celebrate", .65), ("delight", .70), ("wonderful", .65), ("best day", .70),
            ("votes to save", .75), ("save the lighthouse", .70), ("smiles through tears", .65),
            ("answers with a flare", .65), ("beam cuts through", .55), ("finally having a baby", .70)],
    "love": [("loves your", .55), ("regulars", .35), ("mom", .35), ("best friend", .35), ("family", .35),
             ("for their mom", .40), ("together again", .50)],
    "caring": [("saves up", .35), ("gift for their mom", .48), ("your teammate", .32), ("revive", .42),
               ("bring you tea", .48), ("regulars bring", .45), ("tea", .32), ("helps", .40), ("protect", .45)],
    "gratitude": [("bring you tea", .50), ("regulars bring", .45), ("thanks", .72), ("grateful", .72),
                  ("gift", .35), ("show you the gift", .40)],
    "curiosity": [("find a rare", .52), ("find", .28), ("blueprint", .45), ("rare ingredient", .52),
                  ("secret", .55), ("explore", .45), ("mysterious", .52), ("letter", .35), ("discover", .55),
                  ("new display", .25), ("rare blueprint", .55)],
    "optimism": [("clear plan", .45), ("next match", .28), ("new", .18), ("will work", .55), ("can still", .45),
                 ("another chance", .55), ("next time", .40), ("prove it still matters", .55),
                 ("save the lighthouse", .55), ("beam cuts through", .50), ("votes to save", .50)],
    "anger": [("before you can pick", .82), ("grabs the", .55), ("steals", .82), ("never heals", .72),
              ("smurf", .65), ("wipes your team", .82), ("disconnects", .55), ("betray", .85), ("scam", .70),
              ("unfair", .75), ("cheat", .75), ("laughs her out", .58), ("laughs you out", .68),
              ("furious", .85), ("so angry", .82)],
    "annoyance": [("again", .60), ("common gear", .55), ("unfinished", .50), ("nobody visits", .48),
                  ("same daily", .52), ("never heals", .65), ("before you can pick", .68), ("disconnects", .55),
                  ("storm rolls in", .40), ("locks a support", .48), ("only gives", .42), ("still unfinished", .62),
                  ("discounted", .28), ("lag", .55), ("bug", .48), ("crash", .55)],
    "disappointment": [("common gear", .65), ("only gives", .55), ("lose a close fight", .75),
                       ("rank drops", .75), ("loses", .62), ("nobody visits", .55), ("disconnects", .55),
                       ("unfinished", .45), ("empty", .45), ("no one", .50), ("denied", .55), ("missed", .50)],
    "sadness": [("lose", .52), ("loss", .58), ("rank drops", .45), ("alone", .55), ("empty", .50),
                ("nobody visits", .48), ("demolished", .55), ("lost", .50), ("gone", .45), ("leaves", .40),
                ("goodbye", .50), ("crying", .65), ("through tears", .45)],
    "fear": [("knocked down", .75), ("heart pounding", .82), ("low health", .75), ("danger", .75),
             ("attacked", .70), ("wipes your team", .48), ("storm hits", .55), ("loses its radio", .45),
             ("terrified", .85), ("trapped", .65), ("chased", .60), ("crawl behind cover", .68),
             ("climbs the tower in the rain", .45)],
    "nervousness": [("ranked", .45), ("close fight", .50), ("one life", .55), ("tight", .38), ("final round", .55),
                    ("pressure", .45), ("nervous", .80), ("can't stop thinking", .50),
                    ("one week to prove", .60), ("one week", .45)],
    "embarrassment": [("embarrass", .80), ("awkward", .75), ("cringe", .70), ("fumbled", .55), ("laughed at", .50)],
    "admiration": [("loves your new display", .42), ("clutch", .55), ("climbs the tower", .45),
                   ("fixes the old lamp", .45), ("hero", .62), ("brilliant", .65), ("amazing", .70),
                   ("prove it still matters", .50)],
    "amusement": [("lol", .72), ("haha", .72), ("funny", .70), ("joke", .55), ("pun", .55), ("silly", .55),
                  ("banter", .50)],
    "surprise": [("suddenly", .60), ("unexpected", .70), ("out of nowhere", .70), ("can't believe", .55)],
    "realization": [("realize", .55), ("turns out", .55), ("discovers", .45)],
    "disgust": [("disgusting", .80), ("gross", .75), ("vile", .80)],
    "remorse": [("my fault", .80), ("i'm sorry", .75), ("i let", .50), ("regret", .75), ("shouldn't have", .70)],
    "desire": [("want", .35), ("wish", .40), ("craving", .60)],
    "approval": [("good job", .55), ("well done", .65), ("great", .32), ("loves your", .40)],
    "disapproval": [("laughs her out", .62), ("council laughs", .62), ("immoral", .75), ("wrong", .42),
                    ("rude", .55), ("unacceptable", .70), ("shouldn't", .42)],
}


def event_appraisal_prior(text):
    """Return {label: cue_strength 0..1} for goal-relevant game/content beats."""
    low = re.sub(r"\s+", " ", (text or "").lower()).strip()
    prior = {}
    for label, cues in EVENT_CUES.items():
        best = 0.0
        for phrase, weight in cues:
            if re.search(r"(?<![a-z])" + re.escape(phrase) + r"(?![a-z])", low):
                if weight > best:
                    best = float(weight)
        if best > 0:
            prior[label] = best
    # A hostile laugh is not amusement; keep the classifier's surface read from
    # winning the felt response when the beat is mockery.
    if any(p in low for p in ("laughs her out", "laughs you out", "council laughs", "laughed at")):
        prior["_suppress"] = ["amusement"]
    return prior


def _trait_multiplier(label, t):
    """Modest Big Five multipliers. Traits are weak priors; situations dominate."""
    n, e, a, c, o = t["neuroticism"], t["extraversion"], t["agreeableness"], t["conscientiousness"], t["openness"]
    ch = EMOTION_CHANNEL.get(label, "neutral")
    if label in ("fear", "nervousness"):
        m = 1 + 0.22 * n - 0.05 * e - 0.04 * o
    elif label == "disgust":
        m = 1 + 0.08 * n - 0.12 * a + 0.05 * c
    elif label in ("anger", "annoyance", "disapproval"):
        m = 1 + 0.14 * n - 0.22 * a + 0.06 * c
    elif label in ("sadness", "grief", "disappointment"):
        m = 1 + 0.18 * n - 0.10 * e + 0.04 * a
    elif label == "remorse":
        m = 1 + 0.12 * n + 0.12 * c + 0.10 * a
    elif label == "embarrassment":
        m = 1 + 0.18 * n - 0.08 * e + 0.05 * c
    elif ch == "social":
        m = 1 + 0.20 * a + 0.10 * e + 0.06 * o
    elif ch == "reward":
        m = 1 + 0.16 * e + 0.08 * a - 0.09 * n + 0.05 * o
    elif label == "confusion":
        m = 1 + 0.08 * n - 0.08 * o + 0.08 * c
    elif ch == "discovery":
        m = 1 + 0.24 * o + 0.08 * e - 0.05 * c
    else:
        m = 1.0
    return _clamp(m, 0.60, 1.52)


def _value_multiplier(label, persona, lens_w):
    aff = VALUE_AFFINITY.get(label) or {}
    vals = persona["values"]
    bias = sum(w * ((vals[c] - 50) / 50.0) * lens_w.get(c, 1.0) for c, w in aff.items())
    return _clamp(1.0 + 0.28 * bias, 0.78, 1.28)


def _relationship_multiplier(label, rel):
    return RELATIONSHIP_OVERRIDES.get(rel, {}).get(label, 1.0)


def _mood_multiplier(label, m_v, m_a):
    vad = EMOTION_VAD[label]
    return _clamp(1.0 + 0.20 * m_v * vad["v"] + 0.10 * m_a * vad["a"], 0.78, 1.28)


def _round_mood(state):
    return {
        "valence": int(round(state["mood_v"] * 100)),
        "arousal": int(round(state["mood_a"] * 100)),
        "label": mood_label(state["mood_v"], state["mood_a"]),
    }


def _reflective(base, persona, lens_w, strengths, dominant, felt_intensity, felt_intensities):
    lens = LENSES.get(persona["lens"], LENSES["descriptive"])
    name = persona["name"]
    if dominant == "neutral":
        return {
            "stance": "neutral", "fit": 50, "recalcitrant": False, "label": "Neutral",
            "note": f"No strong automatic response surfaced; {name} stays close to baseline.",
            "served_values": [], "conflicted_values": [],
            "regulation": lens["regulation"],
        }
    aff = VALUE_AFFINITY.get(dominant, {})
    support = sum(aff.get(c, 0.0) * strengths[c] for c in aff)
    fit = 28.0 + 0.72 * support
    care_s = strengths["care"] / 100.0
    agree = persona["traits"]["agreeableness"] / 100.0
    low = base.get("text", "").lower()
    schaden = any(w in low for w in SCHADENFREUDE_CUES)
    conflicted = []
    if dominant in HARM_LABELS:
        fit -= 0.17 * felt_intensity * (0.55 * care_s + 0.45 * agree) * (1.1 if dominant in ("anger", "disgust") else 0.85)
        conflicted = [{"id": c, "label": CAP[c], "weight": int(round(strengths[c]))}
                      for c in CONFLICT_VALUES.get(dominant, []) if strengths[c] >= 55.0]
    if schaden and care_s >= 0.55:
        fit -= 0.35 * felt_intensity * care_s
        if not any(c["id"] == "care" for c in conflicted):
            conflicted.append({"id": "care", "label": "Care", "weight": int(round(strengths["care"]))})
    fit = _clamp(fit, 0.0, 100.0)
    fit_int = int(round(fit))
    if fit >= 58:
        stance = "endorsed"
    elif fit >= 43:
        stance = "mixed"
    else:
        stance = "disavowed"
    recalcitrant = felt_intensity >= 45 and fit_int < 48
    if recalcitrant:
        label = "Recalcitrant"
    elif stance == "endorsed":
        label = "Integrated"
    elif stance == "mixed":
        label = "Torn"
    else:
        label = "Disowned"
    served = sorted(
        [(c, strengths[c] * aff.get(c, 0.0)) for c in aff if strengths[c] >= 22.0],
        key=lambda x: -x[1],
    )[:4]
    served_list = [{"id": c, "label": CAP[c], "weight": int(round(strengths[c]))} for c, _ in served]
    conflicted = sorted(conflicted, key=lambda x: -x["weight"])[:3]
    served_names = ", ".join(CAP[x["id"]] for x in served_list[:3])
    conflict_names = ", ".join(CAP[x["id"]] for x in conflicted[:3])
    action = ACTION_TENDENCIES.get(dominant, "act on the feeling")
    if not served_names:
        served_names = "the values in play"
    if stance == "endorsed":
        note = f"{CAP[dominant]} pulls {name} toward {action}. That fits the profile's emphasis on {served_names}."
    elif stance == "mixed":
        note = (f"{CAP[dominant]} pulls {name} toward {action}. It fits {served_names}, but it rubs against "
                f"{conflict_names or 'other values in the profile'}, so the response is only partly endorsed.")
    else:
        note = (f"{CAP[dominant]} pulls {name} toward {action}, but that sits poorly with this profile's values "
                f"({served_names}). It is felt without reflective endorsement.")
    return {
        "stance": stance, "fit": fit_int, "recalcitrant": bool(recalcitrant), "label": label,
        "note": note, "served_values": served_list, "conflicted_values": conflicted,
        "regulation": lens["regulation"],
    }


def simulate_person(base, persona, setting, seconds_since_prev=0.0, state=None, event_prior=None):
    """Simulate a synthetic person's response to one base text read.

    `event_prior` is an optional {label: strength} goal-impact prior used for
    game/content beats (see event_appraisal_prior). It does not change text_read.
    Returns {"public": API-ready person_response, "state": new mood state, "raw": internals}.
    """
    setting = normalize_setting(setting)
    if state is None:
        state = initial_state(persona, seconds_since_prev)
    else:
        state = initial_state({**persona, "mood": {"valence": round(state["mood_v"] * 100), "arousal": round(state["mood_a"] * 100)}}, seconds_since_prev)
    mb_v, mb_a = state["mood_v"], state["mood_a"]
    probs = np.asarray(base["probs"], dtype=float)
    thresholds = np.asarray(base["thresholds"], dtype=float)
    style = base["style"]
    style_cue = float(style.get("intensity_cue", 0.0))
    style_factor = 0.72 + 0.56 * style_cue
    lens_w = lens_salience(persona["lens"])
    traits_c = {k: (persona["traits"][k] - 50) / 50.0 for k in TRAIT_IDS}
    sup = base.get("sup_intensity") or {}
    rel = persona["relationship"]

    intensities = np.zeros(len(LABELS), dtype=float)
    for i, label in enumerate(LABELS[:-1]):
        p, th = float(probs[i]), float(thresholds[i])
        b = max(0.0, (p - 0.30 * th) / (1.0 - 0.30 * th))
        if b > 0:
            b = b ** 0.9
        if label in sup:
            gate = min(1.0, p / max(th, 0.15)) ** 0.5
            b = 0.70 * b + 0.30 * float(sup[label]) * gate
        suppress = set((event_prior or {}).get("_suppress", []))
        if label in suppress:
            b = b * 0.12
        raw_cue = (event_prior or {}).get(label, 0.0)
        cue = float(raw_cue) if isinstance(raw_cue, (int, float)) else 0.0
        if cue > b:
            b = cue
        mult = (_trait_multiplier(label, traits_c) * _value_multiplier(label, persona, lens_w)
                * _relationship_multiplier(label, rel) * _mood_multiplier(label, mb_v, mb_a))
        intensities[i] = _clamp(100.0 * b * style_factor * mult, 0.0, 100.0)

    order = [i for i in np.argsort(-intensities) if LABELS[i] != "neutral"]
    top_i = order[0]
    top_int = float(intensities[top_i])
    dominant = LABELS[top_i]
    if top_int < 10.0:
        dominant = "neutral"
        felt_intensity = int(round(min(20.0, top_int)))
        felt = [{
            "label": "neutral", "intensity": felt_intensity,
            "probability": _r(probs[NEUTRAL], 4), "blurb": EMOTION_BLURB["neutral"],
            "action": ACTION_TENDENCIES["neutral"],
        }]
    else:
        felt_intensity = int(round(top_int))
        felt = []
        for i in order[:8]:
            if intensities[i] < 5.0 and len(felt) >= 1:
                continue
            label = LABELS[i]
            felt.append({
                "label": label, "intensity": int(round(intensities[i])),
                "probability": _r(probs[i], 4), "blurb": EMOTION_BLURB[label],
                "action": ACTION_TENDENCIES[label],
            })
            if len(felt) >= 6:
                break

    # Episode core affect
    if dominant == "neutral":
        ev, ea, ed = 0.35 * mb_v, 0.35 * mb_a, 0.0
    else:
        idxs = [i for i in order if intensities[i] >= 4.0][:8]
        ws = np.array([float(intensities[i]) for i in idxs], dtype=float)
        wsum = float(ws.sum()) or 1.0
        ev = sum(w * EMOTION_VAD[LABELS[i]]["v"] for w, i in zip(ws, idxs)) / wsum
        ea = sum(w * EMOTION_VAD[LABELS[i]]["a"] for w, i in zip(ws, idxs)) / wsum
        ed = sum(w * EMOTION_VAD[LABELS[i]]["d"] for w, i in zip(ws, idxs)) / wsum
        vh = base.get("valence_head")
        if vh is not None:
            ev = 0.78 * ev + 0.22 * (2.0 * float(vh) - 1.0)
        ea = _clamp(ea * (0.88 + 0.24 * style_cue), -1.0, 1.0)
        ev = _clamp(0.90 * ev + 0.10 * mb_v, -1.0, 1.0)
        ea = _clamp(0.90 * ea + 0.10 * mb_a, -1.0, 1.0)
        ed = _clamp(ed, -1.0, 1.0)

    # Felt ambivalence
    pos_mass = _clamp(sum(float(intensities[i]) / 100.0 for i, l in enumerate(LABELS) if l in POSITIVE), 0.0, 1.0)
    neg_mass = _clamp(sum(float(intensities[i]) / 100.0 for i, l in enumerate(LABELS) if l in NEGATIVE), 0.0, 1.0)
    sum_m = pos_mass + neg_mass
    amb_idx = (2.0 * min(pos_mass, neg_mass) / sum_m) if sum_m > 0.02 else 0.0
    mixed = bool(amb_idx >= 0.34 and min(pos_mass, neg_mass) >= 0.10)

    # Expressed after expressiveness and display rules
    expr_factor = 0.30 + 0.70 * person_expr(persona) / 100.0
    rules = DISPLAY_RULES.get(setting, {})
    exp_candidates = []
    for i in order[:10]:
        label = LABELS[i]
        if intensities[i] < 5.0:
            continue
        ex = _clamp(float(intensities[i]) * expr_factor * rules.get(label, 1.0), 0.0, 100.0)
        exp_candidates.append((ex, label))
    exp_candidates.sort(key=lambda x: -x[0])
    expressed = [{"label": label, "intensity": int(round(ex))} for ex, label in exp_candidates[:4] if ex >= 3.0]
    if dominant == "neutral":
        expressed = []
        expressed_dominant = "neutral"
        expressed_intensity = 0
        suppression = 0
    else:
        expressed_dominant = exp_candidates[0][1] if exp_candidates else "neutral"
        expressed_intensity = int(round(exp_candidates[0][0])) if exp_candidates else 0
        ex_dom = _clamp(float(felt_intensity) * expr_factor * rules.get(dominant, 1.0), 0.0, 100.0)
        suppression = int(round(max(0.0, felt_intensity - ex_dom)))

    # Reflective evaluation and recalcitrance
    strengths = value_strengths(persona)
    reflective = _reflective(base, persona, lens_w, strengths, dominant, felt_intensity, intensities)

    # Mood update: move toward episode core affect, scaled by felt intensity
    impact = _clamp(felt_intensity / 100.0, 0.0, 1.0)
    new_v = _clamp(mb_v + impact * 0.42 * (ev - mb_v), -1.0, 1.0)
    new_a = _clamp(mb_a + impact * 0.32 * (ea - mb_a), -1.0, 1.0)
    new_state = {"mood_v": new_v, "mood_a": new_a, "baseline_v": state["baseline_v"], "baseline_a": state["baseline_a"]}
    b_state = {"mood_v": state["baseline_v"], "mood_a": state["baseline_a"]}
    lens = LENSES.get(persona["lens"], LENSES["descriptive"])

    public = {
        "name": persona["name"],
        "felt": felt,
        "dominant": dominant,
        "intensity": felt_intensity,
        "expressed": expressed,
        "expressed_dominant": expressed_dominant,
        "expressed_intensity": expressed_intensity,
        "suppression": suppression,
        "core_affect": {"valence": int(round(ev * 100)), "arousal": int(round(ea * 100)), "dominance": int(round(ed * 100))},
        "ambivalence": {"index": _r(amb_idx), "mixed": mixed, "positive_mass": _r(pos_mass), "negative_mass": _r(neg_mass)},
        "reflective": reflective,
        "action_tendency": ACTION_TENDENCIES.get(dominant, "continue"),
        "mood_before": _round_mood({"mood_v": mb_v, "mood_a": mb_a}),
        "mood_after": _round_mood(new_state),
        "baseline_mood": {
            "valence": int(round(state["baseline_v"] * 100)),
            "arousal": int(round(state["baseline_a"] * 100)),
        },
        "lens": {"id": persona["lens"], "label": lens["label"], "regulation": lens["regulation"]},
    }
    raw = {
        "felt_intensities": intensities, "expressed_intensity": expressed_intensity,
        "ev": ev, "ea": ea, "ed": ed, "mood_before_v": mb_v, "mood_before_a": mb_a,
        "mood_after_v": new_v, "mood_after_a": new_a, "ambivalence_index": amb_idx,
    }
    return {"public": public, "state": new_state, "raw": raw}


def person_expr(persona):
    return persona.get("expressiveness", 55)


# ----------------------------------------------------------------------------- appraisal

def _fallback_appraisal(base, persona, mb_v, mb_a):
    style = base.get("style") or {}
    probs = np.asarray(base["probs"], dtype=float)
    signal = _clamp(float(sum(probs[i] for i, l in enumerate(LABELS) if l != "neutral")), 0.0, 1.5)
    cue = float(style.get("intensity_cue", 0.4))
    raw = np.full(len(APPRAISAL_DIMS), 0.5, dtype=float)
    vad = base["core_affect"]
    raw[APPRAISAL_INDEX["pleasantness"]] = _clamp(0.5 + 0.45 * vad["valence"] / 100.0, 0, 1)
    raw[APPRAISAL_INDEX["unpleasantness"]] = _clamp(0.5 - 0.45 * vad["valence"] / 100.0, 0, 1)
    raw[APPRAISAL_INDEX["goal_relevance"]] = _clamp(0.35 + 0.35 * signal + 0.2 * cue, 0, 1)
    raw[APPRAISAL_INDEX["goal_support"]] = _clamp(0.5 + 0.4 * vad["valence"] / 100.0, 0, 1)
    raw[APPRAISAL_INDEX["suddenness"]] = _clamp(0.35 + 0.4 * cue, 0, 1)
    raw[APPRAISAL_INDEX["urgency"]] = _clamp(0.35 + 0.45 * cue + 0.1 * vad["arousal"] / 100.0, 0, 1)
    raw[APPRAISAL_INDEX["attention"]] = _clamp(0.4 + 0.4 * signal + 0.2 * cue, 0, 1)
    raw[APPRAISAL_INDEX["self_responsblt"]] = _clamp(0.35 + 0.3 * (style.get("i_refs", 0) > 0), 0, 1)
    raw[APPRAISAL_INDEX["other_responsblt"]] = _clamp(0.35 + 0.3 * (style.get("you_refs", 0) > 0), 0, 1)
    raw[APPRAISAL_INDEX["standards"]] = _clamp(0.5 + 0.2 * (style.get("norm_cues", 0) > 0), 0, 1)
    raw[APPRAISAL_INDEX["social_norms"]] = _clamp(0.5 + 0.1 * (style.get("social_cues", 0) > 0), 0, 1)
    return raw


def build_appraisal(base, persona, mood_before_raw, lens_w=None):
    """Return public appraisal block; raw head output lightly adjusted by persona/mood."""
    raw_arr = base.get("appraisal_raw")
    source = "crowd-enVENT supervised head, lightly adjusted by persona traits, mood, core affect, and blame cues"
    mb_v, mb_a = mood_before_raw
    if raw_arr is None:
        raw_arr = _fallback_appraisal(base, persona, mb_v, mb_a)
        source = "surface-cue fallback (crowd-enVENT head unavailable)"
    adj = np.asarray(raw_arr, dtype=float).copy()
    probs = np.asarray(base["probs"], dtype=float)
    style = base.get("style") or {}
    traits = {k: (persona["traits"][k] - 50) / 50.0 for k in TRAIT_IDS}
    n, e, a, c, o = [traits[k] for k in ("neuroticism", "extraversion", "agreeableness", "conscientiousness", "openness")]
    signal = float(sum(probs[i] for i, l in enumerate(LABELS) if l != "neutral"))
    ambiguity = _clamp(1.0 - signal / 1.1, 0.0, 1.0)
    engagement = (sum(persona["values"].values()) / len(persona["values"])) / 50.0 - 1.0  # -1..1
    cue = float(style.get("intensity_cue", 0.3))

    def add(name, delta):
        j = APPRAISAL_INDEX[name]
        adj[j] = _clamp(float(adj[j]) + delta, 0.0, 1.0)

    # Light, inspectable adjustments; the head provides the main signal.
    add("pleasantness", 0.05 * mb_v * (0.5 + ambiguity) + 0.04 * e * ambiguity)
    add("unpleasantness", 0.09 * n * (0.35 + ambiguity) - 0.06 * mb_v * (0.5 + ambiguity) + 0.03 * engagement * ambiguity)
    # Keep the head's pleasantness/unpleasantness from contradicting a clear
    # emotion read (the head was trained on crowd-written event descriptions,
    # not on expressive sentences, so its zero-shot transfer can invert sign).
    vad_v = float(base.get("core_affect", {}).get("valence", 0.0)) / 100.0
    add("pleasantness", 0.36 * vad_v)
    add("unpleasantness", -0.36 * vad_v)
    add("goal_support", 0.16 * vad_v)
    # Explicit blame wording nudges self/other responsibility; the head alone
    # often assigns both, which hides who the sentence blames.
    low = (base.get("text") or "").lower()
    other_blame = any(p in low for p in [
        "you went behind", "you broke", "you lied", "you ruined", "you betrayed", "took it for yourself",
        "your fault", "betrayed", "you never", "you promised", "you smiled, nodded",
    ])
    self_blame = any(p in low for p in [
        "my fault", "i lied", "i let", "i forgot", "i messed up", "i hurt", "my mistake", "i'm sorry",
        "i feel awful", "i shouldn't have", "i regret",
    ])
    if other_blame:
        add("self_responsblt", -0.30)
        add("other_responsblt", 0.30)
    if self_blame:
        add("self_responsblt", 0.20)
        add("other_responsblt", -0.20)
    add("goal_relevance", 0.09 * engagement * (0.5 + ambiguity) + 0.04 * cue)
    add("goal_support", 0.11 * mb_v * (0.4 + ambiguity) - 0.04 * n * ambiguity)
    add("urgency", 0.10 * (cue - 0.3) + 0.05 * mb_a)
    add("self_control", -0.06 * n * (0.4 + ambiguity) - 0.03 * cue)
    add("suddenness", 0.05 * cue - 0.03 * c)

    dims = []
    for j, dim_id in enumerate(APPRAISAL_DIMS):
        v = float(adj[j])
        dims.append({"id": dim_id, "label": APPRAISAL_DISPLAY[dim_id], "value": int(round(v * 100)), "raw": _r(v, 4)})
    highlight_dims = [
        "pleasantness", "unpleasantness", "goal_support", "goal_relevance", "self_responsblt",
        "other_responsblt", "self_control", "urgency", "suddenness", "attention",
    ]
    hs = [d for d in dims if d["id"] in highlight_dims]
    highlights = sorted(hs, key=lambda d: -abs(d["value"] - 50))[:6]
    highlights = [{"id": d["id"], "label": d["label"], "value": d["value"]} for d in highlights]
    return {"dimensions": dims, "highlights": highlights, "source": source}


# ----------------------------------------------------------------------------- object and frame

FRAME_BY_LABEL = {
    "anger": "wrongdoing / violation", "annoyance": "wrongdoing / violation", "disapproval": "wrongdoing / violation",
    "disgust": "wrongdoing / violation", "fear": "threat", "nervousness": "threat",
    "sadness": "loss / vulnerability", "grief": "loss / vulnerability", "disappointment": "loss / vulnerability",
    "remorse": "loss / vulnerability", "embarrassment": "loss / vulnerability",
    "joy": "gain / connection", "excitement": "gain / connection", "amusement": "play / humor",
    "pride": "achievement / status", "relief": "tension release", "gratitude": "gain / connection",
    "love": "gain / connection", "admiration": "valuation / emulation", "approval": "gain / connection",
    "optimism": "possibility / hope", "desire": "wanting / attraction", "caring": "care / protection",
    "curiosity": "discovery / uncertainty", "confusion": "discovery / uncertainty",
    "realization": "discovery / uncertainty", "surprise": "discovery / uncertainty", "neutral": "neutral report",
}


def extract_object(text, base, persona):
    low = (text or "").lower()
    style = base.get("style") or {}
    dom = base.get("dominant", "neutral")
    i_refs, you_refs, they_refs = style.get("i_refs", 0), style.get("you_refs", 0), style.get("they_refs", 0)
    norm_cues, soc_cues = style.get("norm_cues", 0), style.get("social_cues", 0)

    if you_refs > 0 and you_refs >= max(1, i_refs):
        target = "addressee"
    elif they_refs > i_refs and they_refs > 0:
        target = "another person"
    elif i_refs > 0:
        target = "self"
    else:
        target = "situation" if style.get("words", 0) > 0 else "unknown"

    self_blame = any(p in low for p in [
        "my fault", "i messed up", "i hurt", "i broke", "i lied", "i was wrong", "i failed",
        "because of me", "i shouldn't have", "i should have", "i screwed up", "my mistake",
    ])
    other_blame = any(p in low for p in [
        "your fault", "because of you", "betrayed", "lied to me", "you broke", "you ruined",
        "you promised", "they lied", "they betrayed", "their fault", "you never",
    ])
    if self_blame or (dom in ("remorse", "embarrassment") and i_refs > 0):
        agent = "self"
    elif other_blame or (you_refs > i_refs and you_refs > 0 and (norm_cues > 0 or dom in HARM_LABELS | {"fear", "gratitude", "admiration", "disapproval", "disappointment"})):
        agent = "addressee"
    elif they_refs > 0 and (norm_cues > 0 or dom in HARM_LABELS | {"gratitude", "admiration", "disapproval"}):
        agent = "another person"
    elif dom == "neutral":
        agent = "unknown"
    elif i_refs > 0 and dom in ("pride", "joy", "excitement", "relief", "realization"):
        agent = "self"
    else:
        agent = "unknown"

    cert = 0.52 + 0.12 * style.get("certainty_cues", 0) - 0.15 * style.get("uncertainty_cues", 0) \
        - 0.06 * style.get("questions", 0) + 0.22 * (base.get("dominant_probability", 0.5) - 0.35)
    certainty = int(round(_clamp(cert, 0.10, 0.95) * 100))
    certainty_label = "high" if certainty >= 68 else ("medium" if certainty >= 42 else "low")

    past = bool(re.search(r"\b(was|were|had|did|remember|yesterday|last night|used to)\b", low))
    future = bool(re.search(r"\b(will|won't|gonna|going to|tomorrow|next week|soon|plan to|hope to)\b", low))
    temporal = "past and future" if (past and future) else ("past" if past else ("future" if future else "present"))
    frame_dom = dom if dom != "neutral" else base.get("top", [{}])[0].get("label", "neutral")
    framing = FRAME_BY_LABEL.get(frame_dom, "neutral report")
    return {
        "target": target, "agent": agent, "certainty": certainty, "certainty_label": certainty_label,
        "temporal_focus": temporal, "framing": framing,
        "note": "Rough surface-cue heuristic, not a full semantic parse. Missing fields are left as unknown rather than invented.",
    }


# ----------------------------------------------------------------------------- sequence scoring

FUN_WEIGHTS = {"joy": 1.0, "excitement": 1.0, "amusement": 1.0, "pride": 0.85, "gratitude": 0.8, "relief": 0.85,
               "love": 0.85, "optimism": 0.7, "desire": 0.65, "admiration": 0.65, "caring": 0.6, "approval": 0.55}
TENSION_WEIGHTS = {"fear": 1.0, "nervousness": 1.0, "anger": 0.55, "annoyance": 0.35, "surprise": 0.35,
                   "embarrassment": 0.4, "disgust": 0.35}
FRUSTRATION_WEIGHTS = {"anger": 1.0, "annoyance": 0.8, "disappointment": 0.65, "disgust": 0.55, "disapproval": 0.5,
                       "sadness": 0.35, "grief": 0.25, "remorse": 0.3, "nervousness": 0.3, "embarrassment": 0.25}
SATISFACTION_WEIGHTS = {"pride": 1.0, "relief": 1.0, "joy": 0.8, "gratitude": 0.7, "approval": 0.7, "admiration": 0.5,
                        "optimism": 0.5, "love": 0.5, "excitement": 0.5, "amusement": 0.5}
CURIOSITY_WEIGHTS = {"curiosity": 1.0, "surprise": 0.7, "realization": 0.5, "confusion": 0.45, "excitement": 0.25,
                     "optimism": 0.2}


def _wscore(weights, intensities, scale=75.0):
    raw = max(0.0, sum(w * float(intensities[LABEL_INDEX[l]]) for l, w in weights.items()))
    # Satchel-style squash: several emotions can co-occur, so a raw weighted sum
    # would saturate at 100 too easily. Diminishing returns keep the 0..100 scale usable.
    return 100.0 * (1.0 - math.exp(-raw / scale))


def sequence_scores(intensities, ev, ea):
    fun = _wscore(FUN_WEIGHTS, intensities, 75.0)
    tension_raw = _wscore(TENSION_WEIGHTS, intensities, 70.0)
    arousal01 = _clamp((ea + 1.0) * 50.0, 0.0, 100.0)
    tension = _clamp(0.78 * tension_raw + 0.22 * arousal01, 0.0, 100.0)
    frustration = _wscore(FRUSTRATION_WEIGHTS, intensities, 70.0)
    satisfaction = _wscore(SATISFACTION_WEIGHTS, intensities, 68.0)
    curiosity = _wscore(CURIOSITY_WEIGHTS, intensities, 85.0)
    return {
        "fun": int(round(fun)), "tension": int(round(tension)), "frustration": int(round(frustration)),
        "satisfaction": int(round(satisfaction)), "curiosity": int(round(curiosity)),
    }


def _avg(xs):
    return sum(xs) / max(1, len(xs))


def _peak(arc, key):
    if not arc:
        return None
    i = max(range(len(arc)), key=lambda k: arc[k][key])
    e = arc[i]
    return {"index": i, "t": e["t"], "dominant": e["dominant"], "value": e[key]}


def summarize_sequence(arc, persona_name="the player", state=None, mode="game"):
    n = len(arc)
    if not arc:
        return {}, {}
    funs = [e["fun"] for e in arc]
    tens = [e["tension"] for e in arc]
    vals = [e["valence"] for e in arc]
    ints = [e["intensity"] for e in arc]
    i_fun = max(range(n), key=lambda i: funs[i])
    i_frus = max(range(n), key=lambda i: arc[i]["frustration"])
    ending = arc[-1].get("ending_mood") or {"valence": arc[-1]["mood_valence"], "arousal": arc[-1]["mood_arousal"],
                                            "label": mood_label(arc[-1]["mood_valence"] / 100.0, arc[-1]["mood_arousal"] / 100.0)}
    third = max(1, n // 3)
    first = arc[:third]
    middle = arc[third:max(third + 1, n - third)] if n >= 3 else arc[:]
    last = arc[-third:]
    f_start = _avg([e["fun"] + 0.5 * e["valence"] for e in first])
    f_end = _avg([e["fun"] + 0.5 * e["valence"] for e in last])
    f_mid = _avg([e["fun"] + 0.5 * e["valence"] for e in middle])
    tens_mid_drop = (max(tens) - tens[-1]) if n > 1 else 0
    v_range = _clamp(max(vals) - min(vals), 0.0, 100.0)
    fun_std = float(np.std(funs)) if n > 1 else 0.0
    t_peak_idx = max(range(n), key=lambda i: tens[i])

    mood_end_v = arc[-1]["mood_valence"]
    avg_t = _avg(tens)
    if v_range < 14 and fun_std < 11:
        shape = "Flat and steady"
    elif f_end - f_start >= 12 and mood_end_v > -10:
        shape = "Rise and lift"
    elif mood_end_v <= -12 and avg_t >= 45:
        shape = "Tension and fall"
    elif mood_end_v <= -8 and f_end < f_start - 8:
        shape = "Fall and fade"
    elif n >= 3 and mood_end_v > -12 and f_mid < min(f_start, f_end) - 6 and f_end > f_mid + 8:
        shape = "Dip and recovery"
    elif n >= 3 and tens[t_peak_idx] - tens[-1] >= 14 and f_end >= f_start - 5:
        shape = "Tension, then release"
    elif f_mid > f_end + 12 and f_mid > f_start + 5:
        shape = "Spike and settle"
    else:
        shape = "Wandering middle"

    signals = []
    # frustration streak
    run = best_run = 1
    best_end = 0
    for i in range(1, n):
        if arc[i]["frustration"] >= 55 and arc[i - 1]["frustration"] >= 55:
            run += 1
            if run > best_run:
                best_run, best_end = run, i
        else:
            run = 1 if arc[i]["frustration"] >= 55 else 0
    if best_run >= 2:
        signals.append({"type": "warning", "title": "Frustration streak",
                        "detail": f"Frustration stayed at or above 55 for {best_run} beats in a row, ending at beat {best_end + 1}."})
    if arc[i_frus]["frustration"] >= 75:
        signals.append({"type": "warning", "title": "Frustration spike",
                        "detail": f"Frustration peaks at {arc[i_frus]['frustration']} on beat {i_frus + 1} ({CAP.get(arc[i_frus]['dominant'], arc[i_frus]['dominant'])} leads)."})
    # positive drought / no bright beat
    if n >= 3 and max(funs) < 38:
        signals.append({"type": "warning", "title": "No bright beat",
                        "detail": f"The highest fun reading is {max(funs)}; no beat reaches 38."})
    elif n >= 4 and max(funs) >= 38:
        trailing = 0
        for e in reversed(arc):
            if e["fun"] < 25:
                trailing += 1
            else:
                break
        if trailing >= 3:
            signals.append({"type": "warning", "title": "Positive drought",
                            "detail": f"The last {trailing} beats stay below 25 fun."})
    if funs[i_fun] >= 58:
        signals.append({"type": "good", "title": "Bright peak",
                        "detail": f"Fun reaches {funs[i_fun]} on beat {i_fun + 1}, led by {CAP.get(arc[i_fun]['dominant'], arc[i_fun]['dominant'])}."})
    # tension and recovery
    if n >= 3 and tens[t_peak_idx] >= 48 and tens[t_peak_idx] - min(tens[t_peak_idx:]) >= 14:
        signals.append({"type": "good", "title": "Tension release",
                        "detail": f"Tension peaks at {tens[t_peak_idx]} on beat {t_peak_idx + 1} and falls to {min(tens[t_peak_idx:])} by the end."})
    elif _avg(tens) >= 52:
        signals.append({"type": "warning", "title": "Sustained tension",
                        "detail": f"Average tension is {round(_avg(tens))}; the sequence stays activated across beats."})
    recovery = [i for i in range(i_frus + 1, n) if arc[i]["fun"] >= 50 or arc[i]["satisfaction"] >= 55]
    if arc[i_frus]["frustration"] >= 60 and recovery:
        signals.append({"type": "good", "title": "Recovery beat",
                        "detail": f"A satisfying beat lands after the frustration peak (beat {recovery[0] + 1})."})
    if ending["valence"] <= -20:
        signals.append({"type": "warning", "title": "Low ending mood",
                        "detail": f"The sequence ends at mood valence {ending['valence']:+d} ({ending['label']})."})
    elif ending["valence"] >= 25:
        signals.append({"type": "good", "title": "Bright ending mood",
                        "detail": f"The sequence ends at mood valence {ending['valence']:+d} ({ending['label']})."})
    n_mixed = sum(1 for e in arc if e.get("ambivalence", 0) >= 0.45)
    if n_mixed:
        signals.append({"type": "info", "title": "Mixed feelings",
                        "detail": f"{n_mixed} beat{'s' if n_mixed != 1 else ''} carry positive and negative channels at once."})
    if v_range < 14 and fun_std < 11 and not signals:
        signals.append({"type": "info", "title": "Flat affect",
                        "detail": "Valence range and fun variation are both small; the arc stays close to one tone."})
    order = {"warning": 0, "good": 1, "info": 2}
    signals = sorted(signals, key=lambda s: order.get(s["type"], 3))[:5]

    peak_fun = _peak(arc, "fun")
    peak_hard = _peak(arc, "frustration")
    peak_int = _peak(arc, "intensity")
    peaks = {"happiest": peak_fun, "hardest": peak_hard, "most_intense": peak_int}
    verdict = (f"The arc reads as \u201c{shape}\u201d. Fun peaks at {funs[i_fun]} on beat {i_fun + 1}; frustration peaks at "
               f"{arc[i_frus]['frustration']} on beat {i_frus + 1}. It ends {ending['label']} "
               f"(mood V {ending['valence']:+d}, A {ending['arousal']:+d}).")
    summary = {
        "events": n,
        "avg_fun": int(round(_avg(funs))), "peak_fun": int(max(funs)), "peak_fun_index": i_fun,
        "avg_tension": int(round(_avg(tens))), "peak_frustration": int(arc[i_frus]["frustration"]),
        "peak_frustration_index": i_frus,
        "avg_satisfaction": int(round(_avg([e["satisfaction"] for e in arc]))),
        "avg_valence": int(round(_avg(vals))),
        "avg_arousal": int(round(_avg([e["arousal"] for e in arc]))),
        "emotional_range": int(round(v_range)),
        "ending_mood": ending,
        "shape": shape, "signals": signals, "verdict": verdict,
    }
    return summary, peaks
