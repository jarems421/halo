# Halo Experiments and Protocol

All experiments ran on CPU with 2 PyTorch threads, Python 3.12, `torch 2.16.0+cpu`, `transformers 5.27.1`, `numpy 2.5.5`, `scikit-learn 1.10.0`, `scipy 1.18.1`.

## 1. Data

| Data | Use | Split |
|---|---|---|
| GoEmotions (Demszky et al., 2020), agreement-filtered | Core 28-label classifier | 43,410 train / 5,426 dev / 5,427 test (official) |
| SemEval-2018 Task 1 EI-reg English | Intensity heads for anger, fear, joy, sadness | Official IDs: train 1,701 / 2,252 / 1,616 / 1,533; dev 388 / 389 / 290 / 397; test 1,002 / 986 / 1,105 / 975 |
| SemEval-2018 Task 1 V-reg English | Valence head | 1,181 train / 449 dev / 937 test (official IDs) |
| crowd-enVENT (CC BY 4.0) | 21-dim appraisal head | 4,320 train / 540 val / 540 test; seed 3141592654; validation text IDs removed; `hidden_emo_text` input |

Checksums and file inventory: `data/MANIFEST.json`. Details and licenses: `docs/DATA_SOURCES.md`.

## 2. Halo-Nano (from scratch)

`training/train_emotion.py`

- Features: hashed word and character n-grams in 262,144 buckets, bag-of-embeddings (`EmbeddingBag`, dim 128).
- Model: MLP 128 → 256 → 28, dropout 0.25, 28 independent logits.
- Loss: `BCEWithLogitsLoss` with `pos_weight = clip(sqrt(neg/pos), 1, 4)`.
- Optimizer: AdamW, lr 3e-3, weight decay 1e-5. Batch 256. Up to 16 epochs, patience 5 on dev macro-AP.
- Result: best dev macro-AP 0.4255 at epoch 1; overfits after. Test macro-F1 0.412 at 0.5, 0.440 tuned.

## 3. MiniLM head

- Frozen 384-d L2-normalized embeddings from `sentence-transformers/all-MiniLM-L6-v2` (cached in `.cache/`).
- Model: MLP 384 → 384 → 28, dropout 0.25.
- Loss: BCE with the same `pos_weight` scheme.
- Optimizer: AdamW, lr 1e-3, weight decay 1e-2, cosine schedule, batch 256, 70 epochs, early stop on dev macro-AP.
- Result: best dev macro-AP 0.3602 at epoch 6; test macro-F1 0.400 at 0.5, 0.398 tuned.

## 4. Open RoBERTa component (not trained here)

`training/train_roberta_component.py`

- Checkpoint: `SamLowe/roberta-base-go_emotions` (MIT, 124.7M params). The script saves a local copy to `models/roberta_goemotions/` and computes logits on dev and test only. No gradient steps.
- 5,426 dev texts in 154.6 s; 5,427 test texts in 216.2 s.
- Raw test: macro-F1 0.4499 at 0.5; dev-tuned thresholds 0.5066; macro-AP 0.5137; ECE 0.0053.
- Local copy is excluded from git by `.gitignore` because of size. Restore with the script above.

## 5. Ensemble re-tune on dev

`training/retune_emotion_ensemble.py`

1. Fit one temperature per component on dev log loss: Nano 0.6692, MiniLM 0.7393, RoBERTa 1.0706.
2. Grid search weights in steps of 0.05 over the 3-simplex. For each weight vector, tune per-label thresholds on dev (grid 0.06–0.95, step 0.02) and score dev macro-F1. Selected: Nano 0.05, MiniLM 0.15, RoBERTa 0.80; dev macro-F1 0.5532.
3. Fit per-label Platt scaling (`sigmoid(a*z + b)`) on dev log loss with weak L2 on `a`.
4. Tune final per-label thresholds on dev (grid 0.05–0.95, step 0.01).
5. Evaluate frozen test once. 300 bootstrap resamples.

| Model | Macro-F1 @0.5 | Macro-F1 tuned | Macro-AP @0.5 | ECE raw |
|---|---:|---:|---:|---:|
| Nano | 0.4117 | 0.4399 | 0.4148 | 0.0540 |
| MiniLM head | 0.3998 | 0.3976 | 0.3642 | 0.0490 |
| RoBERTa (open) | 0.4499 | 0.5066 | 0.5137 | 0.0053 |
| **3-component ensemble** | **0.4531** | **0.5212** | **0.5275** | 0.0042 |

Final ensemble: macro-P 0.537, macro-R 0.548, micro-F1 0.608, weighted-F1 0.604, samples-F1 0.621, subset accuracy 0.426, Brier 0.0221, ECE 0.0015, CI95 [0.4987, 0.5433].

Ablation — previous two-model ensemble (Nano 0.60 / MiniLM 0.40, no RoBERTa): macro-F1 0.4412 @0.5, 0.4717 tuned, macro-AP 0.4530, raw ECE 0.0217, final ECE 0.00146, CI95 [0.4449, 0.4940]. Adding the open RoBERTa component raised tuned test macro-F1 by about 0.05.

## 6. Error analysis

- Best F1: gratitude .922, amusement .834, love .809, admiration .710, neutral .689, remorse .667.
- Worst F1: realization .199 (support 145), nervousness .267 (23), relief .276 (11), grief .286 (6), annoyance .355 (320), disappointment .356 (151).
- Thresholds are low for some labels (e.g., relief 0.13, disgust 0.15, nervousness 0.38) because dev F1 favored recall.
- Qualitative failures seen during development: sarcastic praise ("Great job, genius...") was read as admiration; subtle betrayal without explicit emotion words was read as neutral; "smiles through tears" needed explicit event cues to register as positive in script mode. The first two are model limits. The third is a domain mismatch handled by sequence cues, not by the classifier.

## 7. Auxiliary heads

`training/train_aux.py` shares frozen MiniLM embeddings. Heads use BCE and dev early stopping, except intensity/valence split selection reported below.

- **Intensity (SemEval-2018 EI-reg):** test Pearson r anger 0.634 (MAE 0.119, n=1,002), fear 0.662 (0.110, 986), joy 0.674 (0.113, 1,105), sadness 0.618 (0.118, 975); mean 0.647. External check on GoEmotions test: mean presence r 0.454 (anger .501, fear .404, joy .432, sadness .479).
- **Valence (SemEval-2018 V-reg):** dev r 0.764, test r 0.722, MAE 0.120, n=937.
- **Appraisal (crowd-enVENT):** 4,320 / 540 / 540 split, hidden 384, dropout 0.25, best epoch 6. Test mean r 0.464, median 0.484, MAE 1.103. Best dims: pleasantness .635, unpleasantness .604, goal support .590, self responsibility .569, other responsibility .551. Weakest: acceptance of consequences .184, consequence predictability .202, urgency .346.

## 8. Hypothesis checks

`python scripts/check_hypotheses.py` runs 12 executable checks mapped to the pre-training hypotheses. Result: **12/12 pass** (saved in `models/hypothesis_checks.json`).

| ID | Check | Observed |
|---|---|---|
| P1 | Profile, not label | 28 probabilities, top-8, alternatives, 3 core-affect axes, uncertainty, ambivalence present |
| P2 | Appraisal as output | 21 dims; crowd-enVENT mean r 0.464; job-event pleasantness 97, goal support 77 |
| P3 | Object/frame heuristic | target=self, agent=self, certainty 56 (medium), note marks heuristic |
| P4 | Felt / shown / evaluated separate | Same text probabilities and felt anger 84 for expressiveness 20 vs 90; expressed 20 vs 43; suppression 64 vs 41; same reflective fit |
| P5 | Mixed feelings | "happy for my sister... also sad": sadness + joy in top 5, pos 0.24, neg 0.95, ambivalence 0.406, mixed=true |
| P6 | Recalcitrance | Care-heavy custom profile feels anger 59 with fit 15 → Recalcitrant, conflicted value: care |
| P7 | No single affective ideal | Classifier output identical under Stoic vs Humean lens; lens label, regulation text, and fit differ (63 vs 65) |
| P8 | Mood background | Same second beat after positive vs negative first beat: prior mood V +13 vs −15; intensity 89 vs 92; mood after beat 2 V −2 vs −20 |
| P9 | Plural values | Six value weights; no global goodness key; conflicted values differ (Iris: care; Rowan: none); served order differs |
| P10 | Standards and agency | Self-blame text → embarrassment 0.784, agent=self, self responsibility 73, standards 54, self control 60 |
| P11 | Inferred, not true state | No true-emotion key; uncertainty 0.518; 3 alternatives |
| P12 | No moral filter | Hostile text returns anger 0.761 normally; no filter/refusal keys; fit only under persona |

These checks validate product semantics, not human psychology. P2 and auxiliary metrics are the only ones tied to held-out human labels.

## 9. Reproducibility notes

- Full logs from training are in `train_emotion.log`, `train_aux.log`, `train_roberta.log`, `retune.log`.
- `training/train_emotion.py` wrote the initial two-model report; `training/retune_emotion_ensemble.py` overwrote `emotion_report.json`, `emotion_config.json`, and `emotion_test_predictions.npz` with the 3-component results while preserving the previous two-model summary.
- Test split policy: all model, ensemble, calibration, and threshold choices were made on dev. Re-running the scripts reproduces the same numbers (fixed seeds; deterministic CPU kernels).
- The UI's example texts were chosen after development probes to show representative paths. Cases where the models failed remain documented in the model card; the model was not trained on them.
