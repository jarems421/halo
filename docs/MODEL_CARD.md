# Halo Model Card (v0.1.0)

## Overview

Halo is an open, local, CPU-runnable emotion judgment and affect simulation stack. It has four layers:

1. A calibrated multi-label emotion classifier for 28 English labels.
2. Auxiliary heads for appraisal (21 dims), intensity (4 emotions), and valence.
3. A synthetic-person simulator with traits, values, mood, display rules, optional philosophical lenses, and reflective evaluation.
4. Sequence tools for game loops, scripts, and speech-track media.

Intended uses: research prototypes, game-design analysis, content and narrative testing, affect-aware UX experiments, and teaching about calibration and appraisal-based affect models.

Out-of-scope uses: high-stakes decisions about people, hiring, clinical diagnosis, surveillance, lie detection, or claims that the model knows someone's true feelings.

## Components and training data

| Component | Type | Training data | Notes |
|---|---|---|---|
| **Halo-Nano** | From-scratch PyTorch hashed n-gram `EmbeddingBag` + MLP. 262,144 buckets, dim 128, hidden 256, dropout 0.25, 28 independent logits. | GoEmotions train (43,410), model selection on dev. | 129 MB checkpoint. Test macro-F1 0.440 with dev-tuned thresholds. |
| **Halo-MiniLM head** | MLP 384 → 384 → 28 over frozen `all-MiniLM-L6-v2` embeddings. | GoEmotions train, dev selection. | 0.6 MB checkpoint. Test macro-F1 0.398. |
| **RoBERTa component** | `SamLowe/roberta-base-go_emotions`, 125M params. | Trained by Sam Lowe on GoEmotions; MIT license. | **Not trained by this project.** Test macro-F1 0.507 tuned. |
| **Appraisal head** | MLP 384 → 384 → 21 sigmoids. | crowd-enVENT (CC BY 4.0), 4,320 / 540 / 540 split (seed 3141592654, validation text IDs removed, input `hidden_emo_text`). | Mean test Pearson r 0.464, MAE 1.10 on 1–5 scale. |
| **Intensity heads** | One scalar head per emotion (384 → 256 → 1). | SemEval-2018 Task 1 EI-reg English, official IDs. | Test r: anger .634, fear .662, joy .674, sadness .618. |
| **Valence head** | Scalar head (384 → 256 → 1). | SemEval-2018 Task 1 V-reg English, official IDs. | Test r .722, MAE .120, n=937. |

Label set (28): admiration, amusement, anger, annoyance, approval, caring, confusion, curiosity, desire, disappointment, disapproval, disgust, embarrassment, excitement, fear, gratitude, grief, joy, love, nervousness, optimism, pride, realization, relief, remorse, sadness, surprise, neutral.

GoEmotions labels are multi-label. `neutral` is mutually exclusive with the emotions in the source data. Halo uses independent sigmoids, not a softmax, so co-occurrence stays visible.

## Evaluation protocol

- Dataset: GoEmotions agreement-filtered official split: 43,410 train / 5,426 dev / 5,427 test. Source: <https://github.com/google-research/google-research/tree/master/goemotions>.
- Seed 42 for training and splits. CPU-only, 2 threads.
- Base heads selected by dev macro average precision. Temperature scaling fitted on dev log loss. Ensemble weights chosen by dev macro-F1 using per-label thresholds tuned on dev (grid 0.05–0.95). Per-label Platt scaling fitted on dev log loss. Final thresholds tuned on dev (grid 0.01 steps).
- The frozen test split was evaluated after all choices were fixed. No test examples were used for training, early stopping, calibration, or weight selection.
- 300 bootstrap resamples of the test split give the macro-F1 confidence interval, computing macro-F1 over labels present in each resample.
- Raw test predictions are saved in `models/emotion_test_predictions.npz` (`Y`, `P_final`, `thresholds`, `P_nano`, `P_mini`, `P_roberta`, `test_texts`).

## Held-out test results

| Component | Macro-F1 @0.5 | Macro-F1 tuned | Macro-AP @0.5 | ECE raw |
|---|---:|---:|---:|---:|
| Halo-Nano | 0.412 | 0.440 | 0.415 | 0.054 |
| MiniLM head | 0.400 | 0.398 | 0.364 | 0.049 |
| RoBERTa (open) | 0.450 | 0.507 | 0.514 | 0.005 |
| **Ensemble** | **0.453** | **0.521** | **0.527** | 0.004 |

Final ensemble: macro-F1 **0.5212** (95% CI **[0.4987, 0.5433]**), micro-F1 0.608, weighted-F1 0.604, samples-F1 0.621, macro-AP 0.527, subset accuracy 0.426, Hamming loss 0.0355, Brier 0.0221, ECE **0.0015**, average labels per text: gold 1.166, predicted 1.369.

Config: ensemble weights Nano 0.05 / MiniLM 0.15 / RoBERTa 0.80. Temperatures Nano 0.6692 / MiniLM 0.7393 / RoBERTa 1.0706. Per-label Platt intercepts/slopes and thresholds are in `models/emotion_config.json`.

Dev results, for comparison: Nano tuned 0.4705, MiniLM tuned 0.4191, previous two-model ensemble 0.5011. The dev-selected three-component ensemble reached 0.5532 during weight search. Test numbers are lower, which is expected.

Previous two-model ensemble (Nano + MiniLM, before the open component): macro-F1 0.441 @0.5, 0.472 tuned, macro-AP 0.453, raw ECE 0.0217. It is retained in the report for transparency.

Per-label highlights:

- Strongest: gratitude 0.922 (support 352), amusement 0.834 (264), love 0.809 (238), admiration 0.710 (504), neutral 0.689 (1,787), remorse 0.667 (56).
- Weakest: realization 0.199 (145), nervousness 0.267 (23), relief 0.276 (11), grief 0.286 (6), annoyance 0.355 (320), disappointment 0.356 (151).

## Auxiliary head results

| Head | Test results |
|---|---|
| Appraisal | mean Pearson r 0.464, median 0.484, MAE 1.103 on 1–5. Best dims: pleasantness .635, unpleasantness .604, goal support .590, self responsibility .569, other responsibility .551. Weakest: acceptance of consequences .184, consequence predictability .202, urgency .346. |
| Intensity | anger r .634 (n=1,002), fear .662 (986), joy .674 (1,105), sadness .618 (975); mean .647. MAE .110–.119. External check on GoEmotions test: presence scores correlate with SemEval intensity labels at mean r .454 (anger .501, fear .404, joy .432, sadness .479), and presence×intensity correlation is similar. |
| Valence | r .722, MAE .120, n=937. |

These are separate tasks and corpora. They are not comparable to 28-label F1 and do not establish transfer across domains.

## Runtime behavior

### Text read (`text_read`)

- 28 calibrated probabilities (`sigmo(id * platt_a + platt_b)` after temperature-scaled blend).
- `detected`: labels whose probability meets their dev-tuned threshold.
- `core_affect`: probability-weighted VAD (valence, arousal, dominance, each −100..100), with a 25% blend of the supervised valence head when non-neutral mass > 0.25.
- `ambivalence`: `2 * min(pos, neg) / (pos + neg)` from probability mass of positive and negative labels. `mixed` is true when ambivalence ≥ 0.34 and both masses ≥ 0.10.
- `uncertainty`: normalized entropy of the 28 probabilities. `alternatives`: the 3 runner-up labels.
- `scene_cues` / `surface_cues` and style features: keyword and punctuation evidence. They are supporting evidence, not causal explanation.

### Synthetic-person layer

All parameters are hand-set design choices informed by the research notes; they are **not** fitted to human data.

- **Traits:** Big Five, 0–100. Weak multipliers (clamped roughly 0.60–1.52) on emotion intensities.
- **Values:** care, fairness, loyalty, authority, sanctity, liberty. Values bias felt emotions through small multipliers and determine reflective fit. There is no global moral score.
- **Expressiveness and display rules:** felt intensity × persona expressiveness × setting rules (private, casual, public, work, competitive). Suppression = felt dominant intensity − expressed dominant intensity.
- **Lenses:** descriptive, Humean, Stoic, Confucian, Buddhist, Ubuntu, Kantian. A lens changes value salience and gives a regulation sentence. It does not change classifier probabilities.
- **Reflective evaluation:** `fit = 28 + 0.72 * value_support`, minus care/agreeableness penalties for harm emotions and schadenfreude cues. Stances: endorsed (≥58), mixed (43–57), disavowed (<43). `recalcitrant` is true when felt intensity ≥45 and fit <48. Fit is relative to the supplied persona only.
- **Mood:** starts from a trait baseline or the supplied mood. Decays toward baseline (valence time constant 900 s, arousal 420 s), then moves toward the episode's affect by up to 42% of the gap (valence) or 32% (arousal), scaled by felt intensity.
- **Object/frame:** surface heuristics for target, agent, certainty, temporal focus, and framing. Marked as a heuristic; unknown fields stay unknown.

### Sequence mode (game, content, media)

Game beats and script lines usually have no speaker expressing emotion. A line such as "The loot chest only gives common gear again" is correctly read as neutral by an expressed-emotion classifier, yet it matters to a player.

For sequences only, Halo computes a hand-set goal-impact prior from phrase cues (`EVENT_CUES` in `halo/simulator.py`). The simulator uses the larger of the classifier-derived intensity and the cue strength for each label. Cues cover gains, losses, threat, unfair blocking, care, curiosity, and mockery. A small suppression rule prevents hostile laughter from being felt as amusement. **`text_read` probabilities are unchanged.** Single-text `/api/analyze` does not use event cues.

This layer is transparent and easy to inspect or edit. It is not a learned semantic parser, and it is not validated as a model of player emotion.

### Media

`ffmpeg` decodes input to 16 kHz mono float32. `faster-whisper tiny.en` (CTranslate2 int8, VAD on) transcribes. Whisper segments merge into windows up to about 19 s / 52 words, capped at 24 windows. Limits: 80 MB, 300 s. Silent or music-only clips return 422. No acoustic emotion features are extracted; only the transcript drives the arc.

## Disclosures and limitations

1. **Not human-level.** Macro-F1 0.521 is near the 0.46 BERT baseline and inside the 0.52–0.54 range of threshold-tuned encoders. It is not evidence of human-like emotion understanding. Halo has not been benchmarked head-to-head against Jev or other systems.
2. **Open component dominates the blend.** The from-scratch Nano scores 0.440 and the MiniLM head 0.398. The 0.521 ensemble puts 80% weight on the open MIT-licensed RoBERTa checkpoint. Reports show components separately.
3. **Expressed/perceived labels, not private states.** GoEmotions captions were annotated by crowdworkers on Reddit comments. Sarcasm, masking, indirection, cultural context, and text-only ambiguity remain hard. The "Joke, landed badly" style case ("Great job, genius...") was misread as admiration by all components during development, so that example was replaced in the UI.
4. **Rare labels are unstable.** Grief has 6 test positives and relief 11. Their per-label scores can move sharply with a few decisions.
5. **Auxiliary transfer is unproven.** Appraisal (crowd-enVENT event descriptions), intensity, and valence (tweets) come from different domains. The public appraisal block is the head plus light inspectable adjustments: persona traits, mood, the read's core affect (because the head sometimes inverts pleasantness sign on expressive sentences), and simple self/other blame wording. `appraisal.dimensions[].raw` is still 0–1 after those adjustments; it is not the pure head output.
6. **Simulator semantics are hypotheses, not findings.** Mood time constants, trait multipliers, display rules, prototype intensity scaling, and reflective fit thresholds are design choices. See `docs/philosophy_hypotheses.md`.
7. **Event cues are hand-set.** See sequence mode above.
8. **Media is speech-track only.** No face, motion, editing, scene, or music semantics; no acoustic emotion model.
9. **No guardrails.** Halo has no content filters, moderation, refusal policy, or imposed morality. It is a descriptive model plus persona-relative simulation. Deployers who need moderation must add it outside Halo. Halo's outputs can still reflect biases in GoEmotions, Reddit, and SemEval data.

## Open components and licenses

| Asset | Source | License |
|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformers | Apache 2.0 |
| `SamLowe/roberta-base-go_emotions` | Sam Lowe, Hugging Face | MIT |
| `faster-whisper` | SYSTRAN | MIT |
| Whisper `tiny.en` weights | OpenAI / CTranslate2 conversion | MIT |
| GoEmotions data | Google Research | Apache 2.0 per its model card; some mirrors list CC BY 4.0 |
| crowd-enVENT | Troiano, Oberländer & Klinger | CC BY 4.0 for data |
| SemEval-2018 Task 1 | NRC / Mohammad et al. | Free for research; NRC terms ask users not to redistribute |

See [DATA_SOURCES.md](DATA_SOURCES.md) for details.

## Files

- `models/emotion_config.json` — blend weights, temperatures, Platt parameters, thresholds.
- `models/emotion_report.json` — full held-out metrics, per-label breakdown, protocol, previous two-model ensemble.
- `models/roberta_component_raw.json` — open component raw test result and dev thresholds.
- `models/appraisal_report.json`, `intensity_report.json`, `valence_report.json` — auxiliary reports.
- `models/hypothesis_checks.json` — executable P1–P12 results.
- `models/` — weights and test predictions.
