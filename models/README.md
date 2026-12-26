# Halo model artifacts

| File | What it is |
|---|---|
| `emotion_config.json` | Runtime config: component weights, temperatures, per-label Platt parameters, thresholds, model dimensions. |
| `emotion_report.json` | Full held-out GoEmotions report: per-component results, final ensemble metrics + CI, per-label breakdown, previous two-model ensemble. |
| `roberta_component_raw.json` | Raw test result and dev thresholds for the open `SamLowe/roberta-base-go_emotions` component. |
| `emotion_nano.pt` | From-scratch hashed n-gram net (129 MB). Kept locally and excluded from Git because it exceeds GitHub's 100 MB file limit; rebuilt by `training/train_emotion.py`. |
| `emotion_mini.pt` | MLP head over frozen MiniLM embeddings. |
| `roberta_dev_logits.npy`, `roberta_test_logits.npy` | Saved logits of the open RoBERTa component, used by the ensemble re-tune. |
| `appraisal_head.pt`, `appraisal_report.json` | 21-dim crowd-enVENT appraisal head and report. |
| `intensity_heads.pt`, `intensity_report.json` | SemEval-2018 EI-reg intensity heads (anger, fear, joy, sadness) and report. |
| `valence_head.pt`, `valence_report.json` | SemEval-2018 V-reg valence head and report. |
| `emotion_test_predictions.npz` | Raw test labels and probabilities for all components and the final ensemble. |
| `hypothesis_checks.json` | Output of `scripts/check_hypotheses.py` (12/12 pass). |
| `minilm/`, `roberta_goemotions/`, `whisper/` | Local copies of the open checkpoints. Excluded from git by `.gitignore`; see `docs/DATA_SOURCES.md`. |

The files served by the web app at `/reports/*` are the JSON reports and predictions in this folder.

Reproduce everything with the commands in the project [README](../README.md#reproduce).
