"""Shared taxonomy, display metadata, and theory-guided constants for Halo."""

LABELS = [
    "admiration", "amusement", "anger", "annoyance", "approval", "caring",
    "confusion", "curiosity", "desire", "disappointment", "disapproval",
    "disgust", "embarrassment", "excitement", "fear", "gratitude", "grief",
    "joy", "love", "nervousness", "optimism", "pride", "realization",
    "relief", "remorse", "sadness", "surprise", "neutral",
]
LABEL_INDEX = {label: i for i, label in enumerate(LABELS)}
NEUTRAL = LABEL_INDEX["neutral"]
N_LABELS = len(LABELS)

POSITIVE = {
    "admiration", "amusement", "approval", "caring", "desire", "excitement",
    "gratitude", "joy", "love", "optimism", "pride", "relief",
}
NEGATIVE = {
    "anger", "annoyance", "disappointment", "disapproval", "disgust",
    "embarrassment", "fear", "grief", "nervousness", "remorse", "sadness",
}
AMBIGUOUS = {"confusion", "curiosity", "realization", "surprise"}

# Core-affect centroids in [-1, 1]. Values are curated for Halo from the
# circumplex / PAD literature and NRC-VAD style word ratings; they are design
# parameters, not measured per-person constants.
EMOTION_VAD = {
    "admiration":      {"v": 0.75, "a": 0.45, "d": 0.05},
    "amusement":       {"v": 0.80, "a": 0.55, "d": 0.35},
    "anger":           {"v": -0.65, "a": 0.78, "d": 0.45},
    "annoyance":       {"v": -0.42, "a": 0.52, "d": 0.22},
    "approval":        {"v": 0.58, "a": 0.30, "d": 0.25},
    "caring":          {"v": 0.68, "a": 0.38, "d": 0.18},
    "confusion":       {"v": -0.15, "a": 0.38, "d": -0.42},
    "curiosity":       {"v": 0.32, "a": 0.52, "d": 0.10},
    "desire":          {"v": 0.50, "a": 0.60, "d": 0.05},
    "disappointment":  {"v": -0.60, "a": 0.30, "d": -0.35},
    "disapproval":     {"v": -0.48, "a": 0.45, "d": 0.30},
    "disgust":         {"v": -0.78, "a": 0.52, "d": 0.15},
    "embarrassment":   {"v": -0.45, "a": 0.58, "d": -0.48},
    "excitement":      {"v": 0.82, "a": 0.85, "d": 0.45},
    "fear":            {"v": -0.78, "a": 0.82, "d": -0.65},
    "gratitude":       {"v": 0.85, "a": 0.36, "d": 0.00},
    "grief":           {"v": -0.90, "a": 0.45, "d": -0.60},
    "joy":             {"v": 0.92, "a": 0.62, "d": 0.55},
    "love":            {"v": 0.90, "a": 0.50, "d": 0.30},
    "nervousness":     {"v": -0.42, "a": 0.66, "d": -0.40},
    "optimism":        {"v": 0.62, "a": 0.46, "d": 0.42},
    "pride":           {"v": 0.72, "a": 0.58, "d": 0.72},
    "realization":     {"v": 0.05, "a": 0.46, "d": 0.00},
    "relief":          {"v": 0.66, "a": -0.25, "d": 0.32},
    "remorse":         {"v": -0.65, "a": 0.45, "d": -0.35},
    "sadness":         {"v": -0.78, "a": 0.20, "d": -0.48},
    "surprise":        {"v": 0.05, "a": 0.82, "d": -0.20},
    "neutral":         {"v": 0.00, "a": 0.05, "d": 0.00},
}

# Sensitivity channels used by the synthetic-person layer.
EMOTION_CHANNEL = {
    "fear": "threat", "nervousness": "threat",
    "anger": "harm", "annoyance": "harm", "disgust": "harm", "disapproval": "harm",
    "sadness": "loss", "grief": "loss", "disappointment": "loss", "remorse": "loss",
    "embarrassment": "social",
    "caring": "social", "gratitude": "social", "love": "social", "admiration": "social", "approval": "social",
    "joy": "reward", "excitement": "reward", "amusement": "reward", "desire": "reward",
    "optimism": "reward", "pride": "reward", "relief": "reward",
    "curiosity": "discovery", "confusion": "discovery", "realization": "discovery", "surprise": "discovery",
    "neutral": "neutral",
}

ACTION_TENDENCIES = {
    "admiration": "emulate or praise",
    "amusement": "laugh and share",
    "anger": "confront, retaliate, or set a boundary",
    "annoyance": "complain or pull away",
    "approval": "endorse and encourage",
    "caring": "comfort and protect",
    "confusion": "pause and ask for clarity",
    "curiosity": "explore and ask questions",
    "desire": "approach and pursue",
    "disappointment": "withdraw and reassess expectations",
    "disapproval": "object and sanction",
    "disgust": "reject and distance",
    "embarrassment": "hide, appease, or repair",
    "excitement": "engage and celebrate",
    "fear": "avoid, escape, or protect",
    "gratitude": "thank and reciprocate",
    "grief": "mourn and seek support",
    "joy": "savor and celebrate",
    "love": "bond and care",
    "nervousness": "prepare or seek reassurance",
    "optimism": "persist and plan",
    "pride": "claim credit and strive",
    "realization": "re-evaluate and pause",
    "relief": "relax and let go",
    "remorse": "apologize and repair",
    "sadness": "withdraw and seek comfort",
    "surprise": "orient and investigate",
    "neutral": "continue",
}

EMOTION_BLURB = {
    "admiration": "respect for someone or something",
    "amusement": "something funny or playful",
    "anger": "a perceived wrong or blocked goal",
    "annoyance": "mild irritation",
    "approval": "agreement, permission, or praise",
    "caring": "concern for someone's welfare",
    "confusion": "loss of understanding",
    "curiosity": "interest in what is unknown",
    "desire": "wanting something",
    "disappointment": "expectation missed",
    "disapproval": "judging something wrong or bad",
    "disgust": "strong aversion",
    "embarrassment": "self-conscious exposure",
    "excitement": "eager activation",
    "fear": "threat and danger",
    "gratitude": "thankfulness for something received",
    "grief": "deep loss",
    "joy": "pleasure and happiness",
    "love": "deep affection or attachment",
    "nervousness": "anticipatory anxiety",
    "optimism": "hope about the future",
    "pride": "satisfaction in achievement or worth",
    "realization": "a new understanding",
    "relief": "tension removed",
    "remorse": "regret for a wrong one caused",
    "sadness": "loss, sorrow, or helplessness",
    "surprise": "unexpected event",
    "neutral": "little or no emotion expressed",
}

APPRAISAL_DIMS = [
    "suddenness", "familiarity", "predict_event", "pleasantness", "unpleasantness",
    "goal_relevance", "chance_responsblt", "self_responsblt", "other_responsblt",
    "predict_conseq", "goal_support", "urgency", "self_control", "other_control",
    "chance_control", "accept_conseq", "standards", "social_norms", "attention",
    "not_consider", "effort",
]
APPRAISAL_DISPLAY = {
    "suddenness": "Suddenness", "familiarity": "Familiarity",
    "predict_event": "Predictability", "pleasantness": "Pleasantness",
    "unpleasantness": "Unpleasantness", "goal_relevance": "Goal relevance",
    "chance_responsblt": "Chance responsibility", "self_responsblt": "Self responsibility",
    "other_responsblt": "Other responsibility", "predict_conseq": "Consequence predictability",
    "goal_support": "Goal support", "urgency": "Urgency", "self_control": "Self control",
    "other_control": "Other control", "chance_control": "Chance control",
    "accept_conseq": "Consequence acceptance", "standards": "Fits own standards",
    "social_norms": "Fits social norms", "attention": "Demands attention",
    "not_consider": "Requires little thought", "effort": "Anticipated effort",
}

MORAL_CONCERNS = [
    {"id": "care", "label": "Care", "hint": "Protect people from harm; respond to suffering."},
    {"id": "fairness", "label": "Fairness", "hint": "Reciprocity, justice, and equal treatment."},
    {"id": "loyalty", "label": "Loyalty", "hint": "Stand by your group, family, and allies."},
    {"id": "authority", "label": "Authority", "hint": "Respect roles, duty, tradition, and order."},
    {"id": "sanctity", "label": "Sanctity", "hint": "Purity, dignity, and sacred boundaries."},
    {"id": "liberty", "label": "Liberty", "hint": "Autonomy, consent, and freedom from domination."},
]
MORAL_IDS = [c["id"] for c in MORAL_CONCERNS]

# Optional philosophical lenses. They never change the base classifier; they
# only shape salience weights and regulation framing in the simulator.
LENSES = {
    "descriptive": {
        "label": "Descriptive (no lens)",
        "blurb": "Report the estimated response without a philosophical prior.",
        "salience": {}, "regulation": "No reflective lens applied.",
    },
    "humean": {
        "label": "Humean sympathy",
        "blurb": "Warm fellow-feeling and the imagined impartial spectator.",
        "salience": {"care": 1.25, "fairness": 1.05, "loyalty": 0.95, "authority": 0.9, "sanctity": 0.6, "liberty": 1.0},
        "regulation": "Calibrate the feeling by asking how an impartial spectator would see it.",
    },
    "stoic": {
        "label": "Stoic",
        "blurb": "Focus on what is up to you; judge impressions before acting.",
        "salience": {"care": 0.9, "fairness": 0.95, "loyalty": 0.8, "authority": 0.75, "sanctity": 0.5, "liberty": 1.2},
        "regulation": "Separate the event from your judgement about it; act only on what you control.",
    },
    "confucian": {
        "label": "Confucian relational",
        "blurb": "Cultivate humane conduct through roles, ritual, and relationships.",
        "salience": {"care": 1.2, "fairness": 1.0, "loyalty": 1.2, "authority": 1.25, "sanctity": 0.8, "liberty": 0.75},
        "regulation": "Ask how humane conduct and right relationship can be practiced here.",
    },
    "buddhist": {
        "label": "Buddhist compassion",
        "blurb": "Meet suffering with compassion; loosen grasping and ill-will.",
        "salience": {"care": 1.3, "fairness": 0.95, "loyalty": 0.85, "authority": 0.7, "sanctity": 0.8, "liberty": 1.1},
        "regulation": "Notice the feeling without grasping; wish well to self and others; reduce harm.",
    },
    "ubuntu": {
        "label": "Ubuntu relational",
        "blurb": "A person is a person through other persons; seek shared dignity.",
        "salience": {"care": 1.25, "fairness": 1.1, "loyalty": 1.2, "authority": 0.85, "sanctity": 0.7, "liberty": 1.0},
        "regulation": "Repair and restore relationship and communal dignity where possible.",
    },
    "kantian": {
        "label": "Kantian respect",
        "blurb": "Treat persons as ends, never merely as means.",
        "salience": {"care": 1.05, "fairness": 1.25, "loyalty": 0.8, "authority": 0.85, "sanctity": 0.6, "liberty": 1.2},
        "regulation": "Ask whether the response treats every person as an end in themselves.",
    },
}

# Crowd-enVENT emotion names -> nearest GoEmotions label for intent labels.
CROWD_EMOTION_MAP = {
    "anger": "anger", "boredom": "neutral", "disgust": "disgust", "fear": "fear",
    "guilt": "remorse", "joy": "joy", "pride": "pride", "relief": "relief",
    "sadness": "sadness", "shame": "embarrassment", "surprise": "surprise",
    "trust": "approval",
}
