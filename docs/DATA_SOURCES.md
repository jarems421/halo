# Data Sources, Licenses, and Checksums

All datasets are stored locally in `data/` as evidence and for offline reproduction. Row counts, SHA-256 checksums, and file inventory are in [`data/MANIFEST.json`](../data/MANIFEST.json) and [`data/README.md`](../data/README.md).

## 1. GoEmotions (Demszky et al., ACL 2020)

- **Used for:** core 28-label emotion classifier (train), early stopping and ensemble/calibration/threshold tuning (dev), one-time held-out evaluation (test).
- **Files:** `data/train.tsv` (43,410), `data/dev.tsv` (5,426), `data/test.tsv` (5,427), `data/emotions.txt`, `data/ekman_mapping.json`, `data/sentiment_mapping.json`.
- **Source:** <https://github.com/google-research/google-research/tree/master/goemotions>
- **Paper:** <https://aclanthology.org/2020.acl-main.372.pdf>
- **License:** Apache 2.0 according to the GoEmotions model card and Hugging Face dataset card. Some secondary pages list CC BY 4.0 for the data. The upstream repository's terms govern use.
- **Known limits:** English Reddit comments; labels are annotators' judgments of expressed or perceived emotion; rare labels have small test support; Reddit demographics and style bias the data.

## 2. SemEval-2018 Task 1: Affect in Tweets (Mohammad et al., 2018)

- **Used for:** intensity heads (EI-reg: anger, fear, joy, sadness) and valence head (V-reg). Test split uses only official IDs (`2017-En-*` / `2018-En-*`), after filtering out the extra "mystery" rows present in the distributed test-gold files.
- **Files:** `data/semeval2018/EI-reg-En-{anger,fear,joy,sadness}-{train,dev,test-gold}.txt`, `Valence-reg-En-{train,dev,test-gold}.txt`.
- **Source:** <https://competitions.codalab.org/competitions/17751>
- **Paper:** <https://aclanthology.org/S18-1001.pdf>
- **Terms:** NRC resources are free for research use with citation. NRC terms ask users not to redistribute the data. The local copies in `data/` remain in this workspace as research evidence, but `data/semeval2018/` is excluded from Git by `.gitignore` so the repository does not redistribute them. Commercial use may require contacting the data owners.
- **Official-ID counts used:** EI-reg train 1,701 anger / 2,252 fear / 1,616 joy / 1,533 sadness; dev 388 / 389 / 290 / 397; test 1,002 / 986 / 1,105 / 975. V-reg 1,181 / 449 / 937.

## 3. crowd-enVENT (Troiano, Oberländer & Klinger, Computational Linguistics 2023)

- **Used for:** 21-dimension appraisal head. Input is `hidden_emo_text` (emotion words masked). Validation text IDs are removed; the remaining generation set is split 80/10/10 with seed 3141592654, reproducing the dataset repo's `scripts/create_splits.py` (4,320 / 540 / 540).
- **Files:** `data/crowd-enVent/crowd-enVent2023.zip` (original archive), `data/crowd-enVent/corpus/crowd-enVent_generation.tsv` (6,600 events), `data/crowd-enVent/corpus/crowd-enVent_validation.tsv` (6,000 validations), `readme.txt`, `LICENSE.txt`.
- **Source:** <https://www.romanklinger.de/data-sets/crowd-enVent2023.zip>
- **Paper:** <https://aclanthology.org/2023.cl-1.1>
- **License:** Data under CC BY 4.0 (see `data/crowd-enVent/LICENSE.txt`). Cite Troiano, Oberländer & Klinger (2023).

## 4. Open model checkpoints

| Checkpoint | Use | License | Local path |
|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` (23M params) | Frozen encoder for MiniLM head, all auxiliary heads, runtime embeddings | Apache 2.0 | `models/minilm/` |
| `SamLowe/roberta-base-go_emotions` (125M params) | Third ensemble component; trained by Sam Lowe on GoEmotions | MIT | `models/roberta_goemotions/` |
| `faster-whisper` `tiny.en` (CTranslate2 int8) | Speech transcription for media uploads | MIT (faster-whisper and Whisper weights) | `models/whisper/` |

Halo did not train any of these checkpoints. The open RoBERTa component receives 80% of the dev-tuned ensemble weight and is shown separately in every report.

## 5. What is not stored

- Reddit raw annotations (the 58k unfiltered GoEmotions files) are not stored; only the agreement-filtered splits are used.
- SemEval multi-label (subtask 5), ordinal, Arabic, and Spanish files are not stored.
- crowd-enVENT `predictions/` and other archive folders beyond the extracted `corpus/` TSVs are inside the zip archive.
- Encoded embedding caches (`.cache/go_*.npy`), the open checkpoints, `models/emotion_nano.pt` (129 MB), and `data/semeval2018/` (research-use terms) are excluded from Git; the checkpoints and embeddings can be re-downloaded or regenerated, and Nano weights can be rebuilt with `training/train_emotion.py`.

## 6. Research sources

Curated references used for design: see `halo/personas.py` `CORE_SOURCES` and the Science tab. Full cited literature (190 unique URLs across four docs) is cataloged in [`research/SOURCES.md`](../research/SOURCES.md) and [`research/sources.json`](../research/sources.json).
