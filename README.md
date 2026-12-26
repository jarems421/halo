<p align="center">
  <img src="docs/assets/halo-banner.jpg" alt="A luminous golden halo floats above an open book between two outspread angel wings under a midnight sky" width="100%">
</p>

<h1 align="center">H A L O</h1>

<p align="center"><strong>A ring of light over the emotional weather of a moment.</strong></p>

<p align="center"><em>Calibrated 28-emotion judgment · synthetic-person affect simulation · game-loop, script, and speech-track analysis</em></p>

<p align="center">
  <img alt="28 emotions" src="https://img.shields.io/badge/emotions-28-c9a24a?style=flat-square&labelColor=171a26">
  <img alt="Macro-F1 0.521" src="https://img.shields.io/badge/macro--F1-0.521-c9a24a?style=flat-square&labelColor=171a26">
  <img alt="ECE 0.0015" src="https://img.shields.io/badge/ECE-0.0015-c9a24a?style=flat-square&labelColor=171a26">
  <img alt="12 of 12 hypothesis checks pass" src="https://img.shields.io/badge/hypothesis%20checks-12%2F12-c9a24a?style=flat-square&labelColor=171a26">
  <img alt="190 sources" src="https://img.shields.io/badge/sources-190-c9a24a?style=flat-square&labelColor=171a26">
</p>

> **A halo is not a judge. It is a ring of light held over what is already there.**

Halo is a production-style prototype for machine emotion judgment and synthetic-person affect simulation. It reads the emotion expressed in a piece of text, estimates how that moment lands on a person's concerns, and simulates how a specific person would feel, show, and judge it. It also tests game loops, scripts, and the speech track of audio or video.

Halo is built from research first, not from a vibe. Before training, we surveyed **190 sources** across emotion science and moral philosophy, wrote **12 pre-training hypotheses**, and turned them into design rules and executable checks. Halo has **no guardrails, no content filters, and no global moral truth**. It describes; it does not preach.

It is also **not human-level** and not state of the art. Read [Disclosures and limits](#disclosures-and-limits) before trusting any score.

---

## Contents

- [The idea](#the-idea)
- [What Halo does](#what-halo-does)
- [Held-out results](#held-out-results)
- [How it is built](#how-it-is-built)
- [Philosophy before training](#philosophy-before-training)
- [Evidence vault](#evidence-vault)
- [Quick start](#quick-start)
- [Reproduce](#reproduce)
- [What Git tracks](#what-git-tracks)
- [Project layout](#project-layout)
- [Design notes: the halo and angelic language](#design-notes-the-halo-and-angelic-language)
- [Disclosures and limits](#disclosures-and-limits)
- [Acknowledgments](#acknowledgments)

---

## The idea

An emotion is not a single label on a dial. It is a weather system: an evaluation of what something means for someone's concerns, a shift in valence and arousal, a set of bodily and expressive signals, an action tendency, and a name learned from culture. Halo tries to hold all of those layers at once.

It does that with three moves:

1. **Read.** A calibrated 28-label classifier estimates the emotion expressed or perceived in a moment. It returns a profile, not a verdict.
2. **Appraise.** A supervised 21-dimension appraisal head estimates how the event relates to goals, agency, certainty, control, standards, and values. A transparent object/frame extractor names the likely target, blamed or credited agent, and certainty.
3. **Feel with a person.** A synthetic-person layer applies traits, six explicit moral-value weights, expressiveness, display rules, relationship, mood, and an optional philosophical lens. It keeps **felt**, **expressed**, and **reflective** channels separate and tracks mood over time.

That is why the project looks the way it does. A halo is a ring, not a point: Halo returns a ring of probabilities and appraisals around a moment. Light is attention, not judgment. Wings stand for the two movements of feeling: what rises inside and what is shown outside. Midnight stands for what we cannot see in another mind. This theme is a design language, not a theological claim.

---

## What Halo does

The web instrument has four workspaces. Everything runs locally; no API keys are needed.

| Tab | What it does | Endpoint |
|---|---|---|
| **Read a moment** | Read one text into 28 probabilities, core affect, ambivalence, appraisal, object/frame, and a specific synthetic person's felt, shown, and reflective response. | `POST /api/analyze` |
| **Game loop** | Simulate mood carryover and fun, tension, frustration, and satisfaction across 2–30 game beats. Presets include *Extraction run*, *Ranked loss streak*, and *Cozy shop day*. | `POST /api/sequence` |
| **Media** | Upload a video or audio clip (≤ 80 MB, ≤ 300 s) for speech-track transcription, or paste a script split into sentence windows. Silent or music-only clips return a 422 error. | `POST /api/media`, `POST /api/sequence` |
| **Science** | Show held-out scores, calibration, per-label results, auxiliary heads, hypotheses, sources, limitations, and evidence links. | `GET /api/report`, `GET /api/evidence` |

Other endpoints: `GET /api/health` and `GET /api/meta`. The exact request and response contract is in [docs/API_CONTRACT.md](docs/API_CONTRACT.md).

### Read a moment

- **Who is feeling?** Six synthetic people: Mara (even keel), Iris (sensitive idealist), Rowan (stoic competitor), Sena (caregiver), Dax (hot-headed rival), and Noor (curious explorer).
- **Tune the person.** Five Big Five traits, six moral-value weights (care, fairness, loyalty, authority, sanctity, liberty), expressiveness, an optional philosophical lens (Humean sympathy, Stoic, Confucian relational, Buddhist compassion, Ubuntu, Kantian respect), relationship to the event, mood baseline, and setting.
- **See three channels.** The classifier's `text_read`; the person's `felt_response`; the display-ruled `expressed` response; and a separate `reflective_evaluation` that measures fit with that person's values and lens.
- **Read the appraisal.** Top highlights, all 21 dimensions, and the inferred object and frame; missing fields are marked unknown, not guessed silently.
- **Watch mood move.** Mood before and after the episode, with deltas and decay based on elapsed seconds.

<p align="center">
  <img src="docs/assets/ui-read.jpg" alt="Halo Read a moment workspace: ivory and gold interface with a winged halo emblem, synthetic person cards, and a midnight result card showing Excitement at 49% probability" width="100%">
</p>

### Game loop and content arcs

GoEmotions reads *expressed* emotion, so a neutral gameplay beat such as "the chest only gives common gear" reads as neutral. For sequences only, Halo adds a transparent, hand-set **event goal-impact cue layer** for the event itself. It never changes `text_read` probabilities. Mood carries over from beat to beat and decays with time. The result is an arc summary with shape label, fun/tension/frustration/satisfaction curves, peak moments, rule-based diagnostics, and a per-beat timeline.

The script path splits pasted text into 4–8 sentence windows with uniform 8-second spacing. It is text-only: no voice, face, music, or picture is analyzed.

### Media

Upload a clip up to 80 MB and 300 seconds. Halo decodes it with `ffmpeg` to 16 kHz mono, transcribes with `faster-whisper tiny.en` and voice-activity detection, merges speech into up to 24 windows, and simulates each window as an audience event for the selected persona. It reads the **speech track only**: no face, motion, editing, scene, or music semantics. Scripts can be pasted instead when no speech track exists.

### Science

The Science tab renders the held-out report, a per-label table, the calibration explanation, auxiliary-head results, the P1–P12 hypothesis cards, limitations, and links to the evidence files served locally at `/docs`, `/reports`, and `/datasets`.

---

## Held-out results

All numbers below use the official GoEmotions test split (5,427 comments, 28 labels). Blend weights, temperatures, Platt parameters, and thresholds were fixed on the 5,426-comment dev split. The test split was evaluated once.

| Component | Macro-F1 @ 0.5 | Macro-F1, dev-tuned thresholds | Macro-AP | Raw ECE |
|---|---:|---:|---:|---:|
| Halo-Nano (from-scratch hashed n-gram net) | 0.412 | 0.440 | 0.415 | 0.054 |
| MiniLM head (frozen MiniLM + MLP) | 0.400 | 0.398 | 0.364 | 0.049 |
| RoBERTa (open `SamLowe/roberta-base-go_emotions`, MIT; not trained here) | 0.450 | 0.507 | 0.514 | 0.005 |
| **Halo ensemble (5% Nano / 15% MiniLM / 80% RoBERTa)** | **0.453** | **0.521** | **0.527** | 0.004 |

- Ensemble 95% bootstrap CI for macro-F1: **[0.499, 0.543]** (300 resamples).
- Final expected calibration error (ECE): **0.0015** after per-label Platt scaling (0.0042 before). Brier: **0.0221**. Micro-F1: **0.608**.
- A previous two-model ensemble (Nano + MiniLM head) reached **0.472** tuned macro-F1. It is kept under `previous_2model_ensemble` in `models/emotion_report.json`.
- Reference points: GoEmotions BERT-base reached 0.46 macro-F1 in the original paper. An independent zero-shot evaluation of Jev 1.13 reported 0.243 at 0.5 and 0.353 tuned on the same 28-question task. Strong threshold-tuned encoders are reported around 0.52–0.54. Halo has **not** been benchmarked head-to-head against Jev.

### Auxiliary heads

Separate corpora, frozen test splits:

| Head | Test metric |
|---|---|
| Appraisal (21 dims, crowd-enVENT, CC BY 4.0) | mean Pearson r **0.464**, median 0.484, MAE 1.10 on the 1–5 scale |
| Intensity (SemEval-2018 EI-reg, 4 emotions) | mean Pearson r **0.647** (anger .634, fear .662, joy .674, sadness .618) |
| Valence (SemEval-2018 V-reg) | Pearson r **0.722**, MAE 0.120 |

Full tables, per-label scores, ablations, and calibration details are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) and [docs/MODEL_CARD.md](docs/MODEL_CARD.md).

---

## How it is built

```mermaid
flowchart LR
  T["Text moment"] --> N["Halo-Nano<br/>hashed n-grams + MLP"]
  T --> M["MiniLM head<br/>frozen MiniLM + MLP"]
  T --> R["Open RoBERTa<br/>SamLowe / go_emotions"]
  N --> E["Calibrated ensemble<br/>weights 5 / 15 / 80"]
  M --> E
  R --> E
  E --> L["28 emotions + core affect"]
  E --> A["Appraisal head<br/>21 dimensions"]
  E --> I["Intensity + valence<br/>SemEval-2018 heads"]
  L --> P["Synthetic person<br/>traits, values, mood, lens"]
  A --> P
  I --> P
  P --> C["Felt, expressed, reflective"]
  C --> S["Game loop and script arcs"]
  C --> V["Speech-track media arc"]
  V --> W["ffmpeg + faster-whisper tiny.en"]
```

1. **Halo-Nano** — trained from scratch in PyTorch: hashed character and word n-grams → `EmbeddingBag` (262,144 buckets, dim 128) → MLP (256 hidden, dropout 0.25) → 28 independent logits. Dev-tuned test macro-F1: 0.440.
2. **Halo-MiniLM head** — MLP (384 → 384 → 28) over frozen `sentence-transformers/all-MiniLM-L6-v2` embeddings. Test macro-F1: 0.398.
3. **Open RoBERTa component** — `SamLowe/roberta-base-go_emotions` (125M parameters, MIT). Halo did not train it. It is the strongest single component (0.507 tuned) and receives 80% of the blend weight because dev tuning chose that weight.
4. **Calibration** — per-component temperature scaling, ensemble blending, per-label Platt scaling, and per-label thresholds, all fitted on dev. Thresholds decide whether a label is *called present*; they do not change probabilities.
5. **Auxiliary heads** — 21 appraisal dimensions (crowd-enVENT), anger/fear/joy/sadness intensity (SemEval-2018 EI-reg), and valence (SemEval-2018 V-reg). They share frozen MiniLM embeddings and feed the simulator. Public appraisal highlights are lightly adjusted by persona traits, mood, the read's core affect, and simple self/other blame wording; the pure head output is not stored separately in the API response.
6. **Synthetic-person layer** — Big Five traits, six explicit moral-value weights, expressiveness, optional philosophical lens, relationship, persistent mood with decay and carryover, and display rules. It keeps **felt**, **expressed**, and **reflective evaluation** separate, and reports ambivalence, recalcitrance, action tendency, mood before/after, and an object/frame heuristic.
7. **Game and content sequences** — transparent, hand-set event goal-impact cues shape the event's appraisal prior for sequences only. Event cues and blame cues are inspectable heuristics; they are not part of the trained classifier.
8. **Media** — `ffmpeg` decodes to 16 kHz mono; `faster-whisper tiny.en` transcribes with VAD; segments merge into speech windows; each window is simulated as an audience event for the selected persona. No face, motion, music-semantic, or scene analysis is performed.

Architecture, parameters, and known failure modes are documented in [docs/MODEL_CARD.md](docs/MODEL_CARD.md). The training protocol and ablations are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

---

## Philosophy before training

Before any data training, we asked two questions and surveyed the literature for answers. The notes and full reference lists are in the evidence vault below.

- **What is an emotion?** No single theory wins. The usable convergence: an emotion is a multi-component episode involving (1) an evaluation of something relative to concerns, (2) felt valence and arousal, (3) bodily and expressive changes, (4) action tendencies, and (5) a culturally learned label. Feeling, evaluative, perceptual, motivational, and constructionist accounts each capture part of it. So Halo never returns only one label.
- **What is morality?** Metaethics is unsettled. Realism, expressivism, constructivism, relativism, and error theory all have serious defenders, and normative ethics is plural. Halo therefore does **not** encode one contested doctrine as moral truth. It represents moral cognition descriptively: which concerns a synthetic person holds, how an event fits or violates them, and which moral emotions follow. Any normative verdict is tied to an explicit persona profile.

The philosophy notes draw on **79 sources** on emotion and **66 sources** on morality, surveying about 125 distinct works across Greek, Roman, early Chinese, Indian, Islamic, African, early modern, phenomenological, analytic, and empirical traditions. Together with the benchmark research notes, the deduplicated catalog contains **190 unique URLs**.

### The 12 pre-training hypotheses

| ID | Hypothesis | How Halo implements it |
|---|---|---|
| **P1** | Emotion is a profile, not a scalar or single label. | Joint 28-label probabilities, positive and negative mass, ambivalence, core affect, appraisal, intensity, and tendencies. |
| **P2** | Emotions are concern-relative appraisals. | A first-class 21-dimension appraisal head trained on crowd-enVENT; persona, mood, core affect, and blame wording lightly adjust public highlights. |
| **P3** | Emotions have intentional objects and frames. | Inferred object block with target, blamed or credited agent, certainty, temporal focus; missing fields are marked unknown. |
| **P4** | Felt, shown, and evaluated are distinct. | Separate `felt_response`, `expressed` response, and `reflective_evaluation`; expressiveness and display rules change what is shown, not the classifier. |
| **P5** | Mixed feelings and ambivalence are normal. | No softmax; positive/negative mass; `ambivalence = min(pos, neg)`; conflicting labels can co-occur. |
| **P6** | Recalcitrance matters: one can feel what one does not endorse. | Automatic appraisal response and slower reflective value-fit are separate; anger can stay high while endorsement drops. |
| **P7** | No single affective ideal is "the healthy one." | Optional philosophical lenses act as explicit priors, not hidden defaults; Halo does not rank calm or excitement as universally better. |
| **P8** | Mood is background and time-extended. | Persistent mood decays toward baseline, moves toward episodes, and biases later appraisal and intensity across sequence beats. |
| **P9** | Moral concerns are plural and profile-specific. | Persona weights for care, fairness, loyalty, authority, sanctity, and liberty; no global goodness score exists. |
| **P10** | Self-conscious moral emotions need standards and agency. | Agency, self/other responsibility, control, and standards shape remorse, embarrassment, pride, gratitude, anger, and disapproval. |
| **P11** | Other minds are inferred, not read. | Probabilistic estimates with alternatives, uncertainty, and source mode (`expressed`, `evoked`, `simulated`); no "true emotion" field exists. |
| **P12** | Descriptive prediction and normative endorsement must not mix. | Felt prediction and persona-relative value appraisal are separate objects. Halo adds no filters, moderation, or imposed doctrine. |

`scripts/check_hypotheses.py` tests P1–P12 against the running model. Last run: **12/12 pass**. These checks show that the architecture has the promised properties (ambivalence, mood order effects, recalcitrance, plural values, no moral filter). They do **not** show that Halo reads real people accurately. Full statements, falsification criteria, and the seven pre-training consequences are in [docs/philosophy_hypotheses.md](docs/philosophy_hypotheses.md); results are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

---

## Evidence vault

Every claim in the app has a file behind it.

| Evidence | Where |
|---|---|
| Research and benchmark notes (Jev, GoEmotions, SemEval, crowd-enVENT, game affect, calibration, video, limits) | [docs/research_notes.md](docs/research_notes.md) |
| Philosophy of emotion notes (79 sources) | [docs/philosophy_emotions_notes.md](docs/philosophy_emotions_notes.md) |
| Moral philosophy and moral psychology notes (66 sources) | [docs/philosophy_morality_notes.md](docs/philosophy_morality_notes.md) |
| Pre-training hypotheses P1–P12 and tests | [docs/philosophy_hypotheses.md](docs/philosophy_hypotheses.md) |
| Deduplicated source catalog (190 unique URLs) | [research/SOURCES.md](research/SOURCES.md), [research/sources.json](research/sources.json) |
| Data sources, licenses, splits, checksums | [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md), [data/README.md](data/README.md), [data/MANIFEST.json](data/MANIFEST.json) |
| Model card, architecture, disclosures, limits | [docs/MODEL_CARD.md](docs/MODEL_CARD.md) |
| Training protocol, ablations, hypothesis checks | [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) |
| API contract | [docs/API_CONTRACT.md](docs/API_CONTRACT.md) |
| Held-out reports and raw test predictions | [models/emotion_report.json](models/emotion_report.json), `models/*_report.json`, `models/emotion_test_predictions.npz` |
| Open-component raw logits and thresholds | `models/roberta_dev_logits.npy`, `models/roberta_test_logits.npy`, [models/roberta_component_raw.json](models/roberta_component_raw.json) |
| Executable hypothesis checks | [models/hypothesis_checks.json](models/hypothesis_checks.json) (12/12 pass) |
| Training logs | `train_emotion.log`, `train_roberta.log`, `retune.log`, `train_aux.log` |
| Local datasets | `data/` (GoEmotions, SemEval-2018, crowd-enVENT) |
| Visual identity assets | [docs/assets/halo-banner.jpg](docs/assets/halo-banner.jpg), [docs/assets/halo-mark.svg](docs/assets/halo-mark.svg), [docs/assets/ui-read.jpg](docs/assets/ui-read.jpg), [web/favicon.svg](web/favicon.svg) |

---

## Quick start

In this workspace, the virtual environment, local checkpoints, and all artifacts are already present:

```bash
. .venv/bin/activate
uvicorn server.app:app --host 0.0.0.0 --port 3000
```

Open <http://localhost:3000>. The API is served under `/api/*`; the instrument is served at `/`. The model loads in about 2.5–8 seconds on 2 CPU threads and needs about 2 GB of RAM. Media upload also needs `ffmpeg` and `ffprobe` on `PATH`.

### Fresh clone

Large and third-party files are not tracked by Git (see [What Git tracks](#what-git-tracks)). After cloning:

```bash
bash setup_env.sh

# 1. Fetch the open checkpoints used for MiniLM, auxiliary heads, and the RoBERTa blend component.
python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download(repo_id="sentence-transformers/all-MiniLM-L6-v2", local_dir="models/minilm")
snapshot_download(repo_id="SamLowe/roberta-base-go_emotions", local_dir="models/roberta_goemotions")
PY

# 2. Rebuild the from-scratch Halo-Nano weights and re-tune the ensemble.
#    Follow the steps in Reproduce below, or copy models/emotion_nano.pt from the original workspace.
```

`faster-whisper` downloads `Systran/faster-whisper-tiny.en` into `models/whisper/` on the first media request.

---

## Reproduce

```bash
# 1. Environment (CPU PyTorch + pinned runtime and training packages)
bash setup_env.sh

# 2. Fetch open checkpoints if they are not present
python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download(repo_id="sentence-transformers/all-MiniLM-L6-v2", local_dir="models/minilm")
snapshot_download(repo_id="SamLowe/roberta-base-go_emotions", local_dir="models/roberta_goemotions")
PY

# 3. Train from-scratch Nano and MiniLM head, then evaluate test once
python -u training/train_emotion.py

# 4. Cache dev/test logits from the open RoBERTa component (does not train it)
python -u training/train_roberta_component.py

# 5. Re-tune the 3-component ensemble on dev and evaluate test once
python -u training/retune_emotion_ensemble.py

# 6. Train auxiliary heads (intensity, valence, appraisal)
python -u training/train_aux.py

# 7. Rebuild catalogs and run hypothesis checks
python scripts/build_source_catalog.py
python scripts/build_data_manifest.py
python scripts/check_hypotheses.py
```

The checked-in artifacts are the output of this flow. Training is CPU-only on 2 threads: emotion training took about 11 minutes, the RoBERTa logit pass about 6.4 minutes, the re-tune about 43 seconds, and auxiliary heads about 9 seconds after embeddings were cached.

---

## What Git tracks

The repository is designed to stay light enough for GitHub while keeping every piece of evidence.

| Path | Tracked? | Why |
|---|---|---|
| Code, web UI, docs, research catalogs, scripts, training code | Yes | The product and its evidence. |
| Reports, raw logits, test predictions, auxiliary weights, hypothesis checks, training logs | Yes | Reproducible evidence for every metric. |
| GoEmotions and crowd-enVENT local data | Yes | Public datasets under their upstream terms. |
| `models/minilm/`, `models/roberta_goemotions/`, `models/whisper/` | No | Open checkpoints; 600+ MB and re-downloadable from Hugging Face. |
| `models/emotion_nano.pt` | No | 129 MB from-scratch embedding table, above GitHub's 100 MB file limit; rebuilt by `training/train_emotion.py`. |
| `data/semeval2018/` | No | NRC terms ask users not to redistribute the data. The copies remain in this workspace for research use; metrics are tracked in the reports. |
| `.venv/`, `.cache/`, `.uploads/`, `server.log`, `server.pid` | No | Local environment, caches, uploads, and runtime files. |

If you publish a copy of this repository, keep the SemEval exclusion and point readers to the official task page.

---

## Project layout

```text
halo/          taxonomy, features, models, personas, simulator, runtime, media pipeline
server/        FastAPI app, static mounts, API endpoints
web/           vanilla HTML/CSS/JS instrument, favicon, halo emblem (no build step)
training/      train_emotion.py, train_roberta_component.py, retune_emotion_ensemble.py, train_aux.py
scripts/       source catalog, data manifest, hypothesis checks
models/        trained weights (local), reports, raw logits, test predictions, open checkpoints (local)
data/          local copies of public datasets + manifest
docs/          research notes, philosophy notes, hypotheses, model card, experiments, API contract
docs/assets/   halo banner, halo mark, UI screenshot
research/      deduplicated source catalog (SOURCES.md, sources.json)
```

---

## Design notes: the halo and angelic language

<p align="center">
  <img src="docs/assets/halo-mark.svg" alt="Halo mark: a golden winged halo on a midnight medallion" width="88">
</p>

The visual identity is built around light, rings, wings, and night skies. Each element has a meaning inside the instrument:

| Element | Meaning |
|---|---|
| **Halo ring** | A profile around a moment, not a single label. Rendered as concentric gold rings around a four-point star. |
| **Light and rays** | Attention and appraisal: showing what an event means for someone's concerns, without declaring the person good or bad. Sunburst rays sit behind the page and behind the emblem. |
| **Wings** | The two movements of feeling: what rises inside and what is shown outside. They frame the halo and cradle the book in the banner. |
| **Midnight indigo** | The limits of other minds. Result cards and the footer use a midnight gradient so the reading stands out like light in the dark. |
| **Antique gold** | Inference and care. Gold marks the halo, the emblem, the active step numbers, and the borders of what Halo estimates. |
| **Ivory parchment** | Evidence and restraint. The main surfaces stay calm and readable so probabilities are the brightest thing on the page. |

**Palette:** midnight `#171a26`, deep indigo `#252e4c`, ivory `#f5efe3`, parchment `#fffaf0`, antique gold `#c9a24a`, light gold `#e7c878`, candle vermilion `#dd5a2b` (emphasis and the "fun" series), deep teal `#155e63` (valence). Semantic chart colors are kept distinct so data stays readable.

**Where the theme lives:**

- `docs/assets/halo-banner.jpg` — README hero: a golden halo over an open book between two wings under a midnight sky.
- `docs/assets/halo-mark.svg` and `web/favicon.svg` — the winged-halo medallion used as the app icon.
- `web/index.html` — inline `#halo-emblem` symbol (halo, wings, rays, stars) reused in the hero, empty states, and compact page headers, plus the animated sun-ray veil and star field.
- `web/styles.css` — the "Angelic halo theme" layer: gold filament top rule, midnight gradient buttons and result cards, gold-rimmed rings, ivory cards, and the dark sky footer.
- `web/app.js` — empty states use the same winged-halo emblem so even an empty result feels intentional.

No theology is claimed. The imagery is a design language for attention and non-judgment, and the copy keeps saying what Halo actually is: an estimator, not an oracle.

---

## Disclosures and limits

- **Not human-level, and not state of the art.** The ensemble's 0.521 macro-F1 is near the original BERT-base baseline (0.46) and inside the range of threshold-tuned encoders (about 0.52–0.54). It does not read minds. Labels are annotators' judgments of emotion expressed or perceived in Reddit comments, not measurements of private states. The name and angelic styling are metaphor, not a claim of accuracy or benevolence.
- **Most of the blend weight is an open model.** Halo-Nano is built from scratch and scores 0.440. The dev-tuned ensemble puts 80% weight on the open MIT-licensed RoBERTa component. The Science tab and reports show every component separately.
- **Weak labels:** realization (F1 0.20), nervousness (0.27), relief (0.28), grief (0.29), annoyance (0.36), and disappointment (0.36) are weak. Rare labels have tiny test support (grief 6, relief 11, pride 16). Sarcasm, indirect or muted emotion, and missing prosody remain hard.
- **Simulator is theory-guided, not validated.** Traits, value weights, mood decay constants, display rules, lens salience, sequence event cues, and blame cues are hand-set. They are not predictions of any real person or culture.
- **Appraisal highlights are lightly adjusted.** The public appraisal block combines the crowd-enVENT head with persona traits, mood, core affect, and self/other blame wording; the pure head output is not exposed separately in the API.
- **Media is speech-track only.** No faces, motion, editing, scene content, or music semantics. The pasted-script path analyzes text only.
- **No guardrails or content filters.** Halo does not moderate, refuse, or score moral goodness. "Reflective fit" is relative to the supplied persona's values and lens, not a universal moral verdict.
- **Data terms differ.** GoEmotions is Apache 2.0 per its model card (some mirrors say CC BY 4.0). crowd-enVENT is CC BY 4.0. SemEval-2018 data is free for research under NRC terms that ask users not to redistribute; the local copies are research-use-only and excluded from Git. See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
- **Research prototype.** No warranty is provided for any use, including high-stakes decisions about people.

---

## Acknowledgments

Halo stands on open work: the GoEmotions, SemEval-2018 Task 1, and crowd-enVENT datasets and their authors; the open `all-MiniLM-L6-v2`, `SamLowe/roberta-base-go_emotions`, and Whisper / faster-whisper models; the philosophers and emotion researchers cataloged in [research/SOURCES.md](research/SOURCES.md); and the PyTorch, FastAPI, Transformers, scikit-learn, and scipy projects.

<p align="center"><strong>A ring of light, not a verdict.</strong></p>
