# Halo data manifest

All files here are local evidence copies of public research datasets. `MANIFEST.json` has full SHA-256 checksums and row counts.

## Datasets

| Dataset | Files | Rows | Upstream | License / terms |
|---|---|---|---|---|
| GoEmotions (Demszky et al., 2020), agreement-filtered | `train.tsv`, `dev.tsv`, `test.tsv`, `emotions.txt`, mappings | 43,410 / 5,426 / 5,427 train/dev/test | https://github.com/google-research/google-research/tree/master/goemotions | Apache 2.0 per the GoEmotions model card (some mirrors list CC BY 4.0 for data) |
| SemEval-2018 Task 1: Affect in Tweets (English) | `semeval2018/*` — EI-reg and V-reg | see table below | https://competitions.codalab.org/competitions/17751 | Free for research; NRC terms ask users to cite the papers and not redistribute. Treat the local copies as research-use-only and check the task terms before republishing. |
| crowd-enVENT (Troiano, Oberländer & Klinger, 2023) | `crowd-enVent/crowd-enVent2023.zip`, extracted `corpus/crowd-enVent_generation.tsv` (6,600 events), `corpus/crowd-enVent_validation.tsv` (6,000 validations) | 4,320 train / 540 val / 540 test after removing validation text IDs and applying the paper's split | https://www.romanklinger.de/data-sets/crowd-enVent2023.zip | CC BY 4.0 for the data (`crowd-enVent/LICENSE.txt`) |

### Counts and splits

- **GoEmotions:** official agreement-filtered split, 28 labels (27 emotions + neutral). Each comment is multi-label; `neutral` is mutually exclusive with the emotions in the source data.
- **SemEval-2018:** test-gold files contain official test rows mixed with extra IDs. Halo keeps only IDs matching `^2018-En-\d+$` for evaluation. Row counts are in the table below and in `MANIFEST.json`.
- **crowd-enVENT:** Halo removes validation text IDs, then uses an 80/10/10 split with seed 3141592654, reproducing `scripts/create_splits.py` from the dataset repo. Model input is `hidden_emo_text` (emotion words masked).

| SemEval task | train rows (official IDs) | dev rows (official IDs) | test-gold rows (official IDs) |
|---|---:|---:|---:|
| EI-reg-En-anger | 1701 (1701) | 388 (388) | 17939 (1002) |
| EI-reg-En-fear | 2252 (2252) | 389 (389) | 17923 (986) |
| EI-reg-En-joy | 1616 (1616) | 290 (290) | 18042 (1105) |
| EI-reg-En-sadness | 1533 (1533) | 397 (397) | 17912 (975) |
| Valence-reg-En | 1181 (1181) | 449 (449) | 17874 (937) |

## External model checkpoints (not datasets, not stored in `data/`)

- `sentence-transformers/all-MiniLM-L6-v2` — frozen sentence encoder for MiniLM head, auxiliary heads, and runtime embeddings. Apache 2.0. Local copy: `models/minilm/`.
- `SamLowe/roberta-base-go_emotions` — open pretrained GoEmotions classifier used as the third ensemble component. MIT. Local copy: `models/roberta_goemotions/`. Trained by its author on GoEmotions; Halo did not train it.
- `faster-whisper` `tiny.en` (CTranslate2 conversion of OpenAI Whisper tiny.en) — speech transcription for uploaded media. faster-whisper is MIT; Whisper weights are MIT. Local copy: `models/whisper/`.

## Files

| Path | Bytes | SHA-256 (first 16) |
|---|---:|---|
| `data/crowd-enVent/LICENSE.txt` | 15,573 | `29bfb8b1631233bc` |
| `data/crowd-enVent/corpus/crowd-enVent_generation.tsv` | 3,717,535 | `3d2536b555ac7005` |
| `data/crowd-enVent/corpus/crowd-enVent_validation.tsv` | 1,447,092 | `ab64ebb18368a034` |
| `data/crowd-enVent/crowd-enVent2023.zip` | 20,407,390 | `61c22527795669a0` |
| `data/crowd-enVent/readme.txt` | 13,511 | `499f59778afb196d` |
| `data/dev.tsv` | 439,059 | `575489c079c9de10` |
| `data/ekman_mapping.json` | 396 | `d6b1fea382917c16` |
| `data/emotions.txt` | 248 | `45c3ef86782d2a4d` |
| `data/semeval2018/EI-reg-En-anger-dev.txt` | 48,369 | `bbce220a30bf3b89` |
| `data/semeval2018/EI-reg-En-anger-test-gold.txt` | 1,317,646 | `e3ba54b5e6cc6b20` |
| `data/semeval2018/EI-reg-En-anger-train.txt` | 206,289 | `401b871be92c09ad` |
| `data/semeval2018/EI-reg-En-fear-dev.txt` | 48,201 | `f9b523a310a1d612` |
| `data/semeval2018/EI-reg-En-fear-test-gold.txt` | 1,298,895 | `d1de0036a38b9052` |
| `data/semeval2018/EI-reg-En-fear-train.txt` | 278,402 | `86b2b01b99bf8b4a` |
| `data/semeval2018/EI-reg-En-joy-dev.txt` | 35,285 | `06fa313261391135` |
| `data/semeval2018/EI-reg-En-joy-test-gold.txt` | 1,294,206 | `3b4c2d8827c75316` |
| `data/semeval2018/EI-reg-En-joy-train.txt` | 194,005 | `e58aa9ed0f566971` |
| `data/semeval2018/EI-reg-En-sadness-dev.txt` | 49,623 | `a83e6f7197e2085e` |
| `data/semeval2018/EI-reg-En-sadness-test-gold.txt` | 1,347,719 | `62e167d8fc128d64` |
| `data/semeval2018/EI-reg-En-sadness-train.txt` | 193,232 | `ddd81a4f8a33b28f` |
| `data/semeval2018/Valence-reg-En-dev.txt` | 56,295 | `859f6443b4e11f6e` |
| `data/semeval2018/Valence-reg-En-test-gold.txt` | 1,344,792 | `dfec193a248d63a2` |
| `data/semeval2018/Valence-reg-En-train.txt` | 146,309 | `7181e15f017e09ec` |
| `data/sentiment_mapping.json` | 367 | `801f6f028082141b` |
| `data/test.tsv` | 436,706 | `0587b2dd8b27b973` |
| `data/train.tsv` | 3,519,053 | `1c254a142be5c00e` |

Full hashes: [`MANIFEST.json`](MANIFEST.json).

