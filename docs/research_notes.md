# Halo — Research and Evidence Notes

**Compiled:** 26 December 2026  
**Purpose:** Evidence base for Halo, a System One-style emotion-judgment model and synthetic-person affect simulator. This file records what the cited work empirically shows, what Halo borrows as a design pattern, and what Halo cannot claim without its own held-out evaluation.

**Evidence labels used below**

- **Empirical:** a finding reported by the cited study or benchmark.
- **Model design:** an architecture or engineering method taken from prior work.
- **Halo heuristic:** a proposed design choice that is *not* validated as a model of real people.

---

## 1. TypeSafe AI's Jev and the System One pattern

**Empirical / vendor documentation.** Jev is TypeSafe AI's flagship model and the first "System One" model, named after Kahneman's fast, intuitive mode of thought ([TypeSafe docs](https://docs.typesafe.ai/concepts/system-one)). It takes a *state* and typed *questions* and returns typed answers and probabilities instead of text: Choice (option plus probabilities and confidence), Score (rubric position), Noul (probability a statement is true), and Box (image region). Current docs also list image input ([TypeSafe docs](https://docs.typesafe.ai/concepts/system-one)). TypeSafe says Jev is trained with Reinforcement Learning for Calibrated Decisions (RLCD) and claims large speed and efficiency gains ([TypeSafe blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev)).

**Empirical.** An independent zero-shot evaluation of `jev-1.13.0` covered 37 datasets and 346,009 requests; pooled top-option expected calibration error (ECE) over 22 Choice datasets was **0.028** ([arXiv:2609.37647](https://arxiv.org/html/2609.37647)). But on GoEmotions asked as 28 independent Noul questions, probabilities over-predicted "yes" (mean 0.209 against an observed 0.041; ECE 0.168), with macro-F1 **0.243 at threshold 0.5** and **0.353 tuned** ([arXiv:2609.37647](https://arxiv.org/html/2609.37647)). A separate registered test on 799 yes/no coding-agent decisions found calibration inconclusive (ECE 0.045, 95% CI 0.031–0.068 vs a 0.05 line) and lower accuracy than two general models on those items ([Sentient Index Labs](https://sentientindexlabs.com/publications/silt-rp-009)). Calibration and accuracy are task-dependent, even for Jev.

**Why this fits Halo.** Emotion judgment is a closed-set decision, not an essay; typed outputs let game code threshold, rank and log estimates directly. Jev's GoEmotions result warns that independent binary questions are weaker than joint multi-label training. **Halo design:** one joint 28-way head, per-label calibrated probabilities, and typed appraisal and persona outputs.

---

## 2. Text emotion data and taxonomies

### GoEmotions

**Empirical.** GoEmotions has **58,009** English Reddit comments annotated by **82 raters** for **27 emotions plus neutral** (3 or 5 raters each), with 12 positive, 11 negative, 4 ambiguous emotions plus neutral ([Demszky et al., 2020](https://aclanthology.org/2020.acl-main.372.pdf); [Google Research](https://research.google/blog/goemotions-a-dataset-for-fine-grained-emotion-classification)). The agreement-filtered release has **43,410 train / 5,426 dev / 5,427 test** examples ([README](https://github.com/google-research/google-research/blob/master/goemotions/README.md)). Fine-tuning BERT-base reached **0.46 average (macro) F1** on the 28-label task, 0.64 on an Ekman six-emotion grouping and 0.69 on sentiment ([Demszky et al., 2020](https://aclanthology.org/2020.acl-main.372.pdf); [Limits paper](https://aclanthology.org/2021.findings-emnlp.219.pdf)). The 27 emotions are admiration, amusement, anger, annoyance, approval, caring, confusion, curiosity, desire, disappointment, disapproval, disgust, embarrassment, excitement, fear, gratitude, grief, joy, love, nervousness, optimism, pride, realization, relief, remorse, sadness and surprise.

**Halo design choice.** GoEmotions is the training target because it is public, multi-label, moderately large and fine-grained. Its limits matter: it is English Reddit text, labels capture emotion *expressed or perceived in a comment*, and rare classes have tiny test support (grief 6, relief 11, pride 16) ([SamLowe model card](https://huggingface.co/SamLowe/roberta-base-go_emotions)).

### SemEval-2018 Task 1 (Affect in Tweets)

**Empirical.** This benchmark added real-valued intensity labels to about 22,000 English, Arabic and Spanish tweets using Best–Worst Scaling (~700,000 annotations), with split-half reliability 0.82–0.92 ([Mohammad et al., 2018](https://aclanthology.org/S18-1001.pdf); [Mohammad & Kiritchenko, 2018](https://aclanthology.org/L18-1030.pdf)). Subtasks cover emotion intensity regression/ordinal classification for anger, fear, joy and sadness, valence regression/classification, and 11-emotion multi-label classification. The English multi-label split is 6,838/886/3,259 ([data card](https://huggingface.co/datasets/araoye01/sem_eval_2018_task_1)); intensity regression uses Pearson correlation ([task paper](https://aclanthology.org/S18-1001.pdf)).

**Recommended use.** SemEval intensity labels are the natural supervision source for calibrated intensity. If Halo's intensity layer is heuristic, state that plainly.

### Crowd-ENVENT and appraisal annotation

**Empirical.** Crowd-enVENT contains **6,600** crowd-written emotion-inducing event descriptions, each annotated by its author on **21 appraisal dimensions** (1–5 scale) plus an emotion label; 1,200 items were also annotated by five external readers ([Troiano et al., 2023](https://direct.mit.edu/coli/article/49/1/1/112909/Dimensional-Modeling-of-Emotions-in-Text-with); [CLPsych 2025](https://aclanthology.org/2025.clpsych-1.1.pdf)). Variables include suddenness, goal relevance, own/other/situational responsibility, goal support, urgency, control, internal standards, social norms, attention and effort ([dataset repo](https://github.com/sarnthil/crowd-enVent-modeling)). AppraisePLM, trained on crowd-enVENT, predicts appraisal dimensions and emotion classes and reports gains over prior appraisal models ([CoNLL 2025](https://aclanthology.org/2025.conll-1.16.pdf)).

**Recommended use.** Crowd-enVENT fits a supervised appraisal head. A rule-based appraisal mapping is an interpretable interim design, **not** equivalent to training and validating on these labels.

---

## 3. What current GoEmotions classifiers actually score

**Empirical benchmark table (test split, 28 labels):**

| Model | Threshold 0.5 macro-F1 | Tuned-threshold macro-F1 | Source |
|---|---:|---:|---|
| BERT-base baseline (2020) | — | 0.46 | [Demszky et al.](https://aclanthology.org/2020.acl-main.372.pdf) |
| SamLowe/roberta-base-go_emotions (125M) | 0.450 | 0.519 (simple-mean 0.541 in its own notebook) | [SamLowe](https://huggingface.co/SamLowe/roberta-base-go_emotions), [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base) |
| Horizon-Labs multilingual-emotions-small (141M) | 0.447 | 0.494 | [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base) |
| Horizon-Labs multilingual-emotions-base (308M) | 0.473 | 0.516 (0.520 mean of two seeds) | [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base) |
| AnasAlokla/multilingual_go_emotions | 0.455 | 0.538 | [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base) |
| RoBERTa-large + focal loss (self-reported) | — | 0.533 | [AliceYin model card](https://huggingface.co/AliceYin/goemotions-roberta-large-focal-sota) |
| Jev 1.13, GoEmotions as separate Nouls | 0.243 | 0.353 | [arXiv:2609.37647](https://arxiv.org/html/2609.37647) |

**Interpretation.** Threshold choice moves the headline by several F1 points: SamLowe reports 0.450 at 0.5 and 0.541 per-label tuned for simple-mean F1, while Horizon-Labs reports 0.519 for the same checkpoint under its tuning protocol ([SamLowe](https://huggingface.co/SamLowe/roberta-base-go_emotions), [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base)). Strong fine-tuned encoders sit around **0.52–0.54 macro-F1**, not near 1.0, and performance is uneven: gratitude exceeds 0.9 while relief, realization, disappointment, embarrassment, annoyance and nervousness are weakest ([Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base)). Benchmark scores also overstate robustness: when annotators rephrased GoEmotions items to remove obvious emotion words while preserving meaning, a fine-tuned model fell from 0.65 to 0.15 F1 and BERT fell to 0.05 after four rounds ([Hard Emotion Test, NAACL 2025](https://aclanthology.org/2025.findings-naacl.443.pdf)). General-LLM comparisons depend heavily on prompting and model version; a 2026 systematic review of 30 papers reported five evaluated LLMs at 0.125–0.346 macro-F1 on full GoEmotions ([preprint](https://xsci.com/preprint/doi/10.66977/xsci.2610.000g.pdf)). Protocols differ, so Halo must report its own frozen test protocol.

---

## 4. Psychological grounding for a synthetic person

### OCC appraisal theory

**Empirical / theory.** OCC (Ortony, Clore & Collins, 1988; revised 2022) treats emotions as valenced reactions to **events** (desirability relative to goals), **actions of agents** (praiseworthiness relative to standards and norms) and **objects** (appeal relative to tastes) ([Cambridge, 2022](https://www.cambridge.org/core/books/abs/cognitive-structure-of-emotions/appraisal-the-value-system-and-primary-sources-of-intensity/A42C0763DCFB4AF678BF0F26EA422085); [Clore & Ortony, 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC4243519)). It distinguishes 22 emotion types and is a structural account, not a validated processing timeline ([Clore & Ortony, 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC4243519)). Halo's appraisal block uses these variables.

### ALMA and PAD

**Model design.** ALMA layers short-term **emotions**, medium-term **moods** and long-term **personality** ([Gebhard, 2005](https://alma.dfki.de/papers/aamas05.pdf)). It combines OCC with the Big Five and Mehrabian's Pleasure–Arousal–Dominance (PAD) mood space, each axis in [-1, 1] ([Gebhard & Kipp, 2006](https://alma.dfki.de/papers/iva06.pdf)). Personality sets default mood and modulates intensity; mood amplifies or dampens emotions; emotions decay and shift mood toward their PAD octant, while mood drifts back to default ([Gebhard, 2005](https://alma.dfki.de/papers/aamas05.pdf)).

**Empirical, but limited.** In a small German questionnaire study, 24 ALMA emotions averaged 4.07 and 8 moods 3.81 on a 1–5 plausibility scale (midpoint 3); all emotions except hate and fear were significantly plausible ([Gebhard & Kipp, 2006](https://alma.dfki.de/papers/iva06.pdf)). This supports *believability of simulated characters*, not prediction of any real individual.

### GAMYGDALA and game integration

**Model design.** GAMYGDALA is an OCC-based engine for non-player characters: developers define goals and annotate events by goal impact; the engine returns emotions, relationship-based social emotions, intensity, decay and PAD values independently of the game AI ([Popescu, Broekens & van Someren, 2013](https://ii.tudelft.nl/~joostb/files/Popescu_Broekens_Someren_2013.pdf)). Its contribution is a practical, grounded architecture and efficiency for many NPCs, not human-level prediction. **Halo choice:** the game-loop tester follows this event-to-goal pattern.

### Mood dynamics

**Model design.** Marinier and Laird (2007) let mood "chase" emotion: each cycle mood moves 10% toward the current emotion and decays 1% toward neutral; emotion and mood combine into feeling ([Marinier & Laird, 2007](https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/marinier_laird_cogsci_2007_computationalmodeling.pdf)). Those are experimental model values, not human constants. **Halo heuristic:** exponential decay plus partial carryover is transparent, with time constants exposed as tunable parameters.

### Big Five and individual differences

**Empirical.** Among 500 participants facing two emotional scenarios, neuroticism's link to feeling and autonomic arousal was mediated by appraisals of negative consequences, powerlessness and consequences adjustment, with different paths by scenario valence ([Sacchi & Dan-Glauser, 2025](https://journals.sagepub.com/doi/full/10.1177/00332941251335575)). An integrative review finds personality shapes appraisals, which shape emotional outcomes, though evidence is uneven across traits ([Sacchi & Dan-Glauser review](https://pmc.ncbi.nlm.nih.gov/articles/PMC12758648)). A 2026 systematic review links neuroticism most consistently to stronger negative affect, stressor sensitivity and slower recovery; extraversion and conscientiousness to more positive profiles; openness is heterogeneous; agreeableness is mostly prosocial but context-dependent ([PLOS One, 2026](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0357470)). Neuroticism predicted reactivity in ambiguous "weak" situations but barely in strong ones (six experiments, N=1,552) ([Wenzel et al., 2026](https://journals.sagepub.com/doi/full/10.1177/08902070251409429)). A meta-analysis found 75% of hypothesized appraisal–emotion links significant, mean r = .33 ([meta-analysis](https://psycnet.apa.org/fulltext/2025-34347-001.html)).

**Halo heuristic, with constraints.** Persona traits should be modest multipliers on sensitivity and appraisal, strongest for ambiguous stimuli. Avoid deterministic stereotypes. This layer is a theory-inspired simulation, not a personality test or clinical instrument.

---

## 5. Video and content: what evokes emotion in viewers

**Empirical datasets.**

- **LIRIS-ACCEDE:** 9,800 8–12-second excerpts from 160 Creative Commons films, ranked by about 1,500 crowdworkers from 89 countries on induced valence and arousal; 30 films also have continuous ratings ([dataset site](https://liris-accede.ec-lyon.fr/); [ACM Datasets Column](https://dl.acm.org/doi/fullHtml/10.1145/3310195.3310201)). It separates *intended*, *induced* and *expected* emotion; annotations represent expected audience emotion ([ACM](https://dl.acm.org/doi/fullHtml/10.1145/3310195.3310201)).
- **VCE:** 61,046 videos (50,000 train / 11,046 test), average 14.1 s, 27 viewer-evoked emotion categories with intensity ratings. Videos were shown **without audio** ([NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/75ff01252ab45ce278cb060effce4ca1-Abstract-Datasets_and_Benchmarks.html); [repo](https://github.com/hendrycks/emodiversity)).
- **VEATIC:** 124 movie, documentary and home-video clips, continuous per-frame valence/arousal ratings from 192 annotators, focused on character affect in context ([VEATIC](https://veatic.github.io/); [WACV 2024](https://openaccess.thecvf.com/content/WACV2024/papers/Ren_VEATIC_Video-Based_Emotion_and_Affect_Tracking_in_Context_Dataset_WACV_2024_paper.pdf)).

**Modality evidence.** On the extended COGNIMUSE corpus (12 half-hour clips), audio predicted viewer arousal better than RGB or optical flow alone (r = 0.44 vs 0.31 and 0.34); fusion was best, while valence was weak for every modality (r = 0.05–0.18) ([Thao et al., ICCVW 2019](https://openaccess.thecvf.com/content/ICCVW_2019/papers/CVPM/Thao_Multimodal_Deep_Models_for_Predicting_Affective_Responses_Evoked_by_Movies_ICCVW_2019_paper.pdf)). A later attention model also found audio more influential than video or subtitles ([AttendAffectNet, 2021](https://www.mdpi.com/1424-8220/21/24/8356)).

**What this means for Halo.** Transcript-only analysis misses music, prosody, sound design, faces, motion, editing and silence. Halo's media path must be described as **speech-content and audio-track analysis**, not full video emotion understanding.

---

## 6. Calibration and evaluation rules Halo should follow

**Model design / empirical.**

1. **Joint multi-label training beats independent binary questions.** Jev's independent Noul answers were miscalibrated and scored 0.243 macro-F1 at 0.5; joint training and thresholding is the standard GoEmotions setup ([arXiv:2609.37647](https://arxiv.org/html/2609.37647); [Demszky et al.](https://aclanthology.org/2020.acl-main.372.pdf)).
2. **Tune on dev, never test.** SamLowe and Horizon-Labs tune per-label thresholds on GoEmotions validation and freeze them before test ([SamLowe](https://huggingface.co/SamLowe/roberta-base-go_emotions); [Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base)). All development choices (ensemble weights, thresholds, calibration) use dev only.
3. **Report macro-F1, micro-F1, per-label F1 with support, and probabilities.** Macro-F1 weighs rare labels equally; micro-F1 is dominated by common labels. SamLowe's tuned table shows 0.92 F1 for gratitude beside 0.25 for relief ([SamLowe](https://huggingface.co/SamLowe/roberta-base-go_emotions)).
4. **Measure calibration explicitly.** Perfect calibration means predictions made with probability *p* are correct about *p* of the time; ECE bins predictions and averages |accuracy − confidence|. Modern networks are often miscalibrated, and **temperature scaling** — dividing logits by a validation-fitted scalar > 0 — is a strong, simple fix ([Guo et al., ICML 2017](http://proceedings.mlr.press/v70/guo17a/guo17a.pdf); [Desai & Durrett, EMNLP 2020](https://aclanthology.org/2020.emnlp-main.21.pdf)). For multi-label outputs, use per-label temperature or Platt/logistic calibration. Report test ECE (state bins, e.g. 10–15 equal-width) before and after calibration ([Guo et al.](http://proceedings.mlr.press/v70/guo17a/guo17a.pdf)).
5. **Do not mix incompatible metrics.** Jev's Noul score, Horizon-Labs' table and SamLowe's tuned simple mean use different questions and tuning protocols; compare them only with those caveats.

---

## 7. What Halo can and cannot claim

**Unsupported claims to avoid**

- *"Incredibly accurate human emotion reading, far beyond today's LLMs."* No cited evidence supports this. Fine-tuned encoders sit near 0.52–0.54 macro-F1 on GoEmotions ([Horizon-Labs](https://huggingface.co/Horizon-Labs/multilingual-emotions-base); [AliceYin](https://huggingface.co/AliceYin/goemotions-roberta-large-focal-sota)), and rephrasing without emotion keywords collapses performance ([NAACL 2025](https://aclanthology.org/2025.findings-naacl.443.pdf)). Halo is not a general-purpose LLM.
- *"Halo knows what someone really feels."* Text classifiers infer emotion expressed or perceived in text. Third-party annotation of writers' private states has significant limits for humans and LLMs alike ([ACL 2025](https://aclanthology.org/2025.acl-long.1042.pdf)); expressed emotions are harder to recover than readers' impressions ([EMNLP 2021](https://aclanthology.org/2021.findings-emnlp.219.pdf)).
- *"Culture-neutral."* Emotion concepts vary across cultures, and LLMs and multilingual models show Western/English biases ([CULEMO, ACL 2025](https://aclanthology.org/2025.acl-long.925.pdf); [WASSA 2023](https://aclanthology.org/2023.wassa-1.19.pdf)). Halo trains on English Reddit comments.
- *"Persona numbers are measured psychology."* The OCC/ALMA/GAMYGDALA/mood/personality layer is a theory-guided simulation; ALMA's validation was a small plausibility study, not predictive validation ([Gebhard & Kipp, 2006](https://alma.dfki.de/papers/iva06.pdf)).
- *"Full video understanding."* Transcript-only analysis cannot capture music, faces, motion or prosody; audio carries strong signal and even multimodal valence prediction is weak ([Thao et al., 2019](https://openaccess.thecvf.com/content/ICCVW_2019/papers/CVPM/Thao_Multimodal_Deep_Models_for_Predicting_Affective_Responses_Evoked_by_Movies_ICCVW_2019_paper.pdf); [AttendAffectNet, 2021](https://www.mdpi.com/1424-8220/21/24/8356)).

**Claims Halo may make only if its artifacts support them**

- "Trained from scratch on the public GoEmotions train split and evaluated on the frozen test split" — with exact macro-F1, micro-F1, per-label F1, ECE and Brier score from `models/report.json`.
- "Typed System One-style judgments" — 28 emotion probabilities, valence/arousal/dominance, appraisal estimates and persona responses, with measured latency.
- "Theory-grounded synthetic-person simulation" — informed by OCC, ALMA, GAMYGDALA, mood dynamics and Big Five research, not a validated individual assessment.
- "Speech-track video analysis" — limited to what was processed (transcript and, if present, acoustic features), never full audiovisual emotion understanding.

**Bottom line.** Halo's defensible contribution is engineering: a joint fine-grained emotion model, calibrated thresholds and a transparent synthetic-person simulator with typed outputs. The evidence does not justify claims of human-level or state-of-the-art emotional accuracy.

---

## References

1. TypeSafe AI — System One docs: https://docs.typesafe.ai/concepts/system-one
2. TypeSafe AI — Introducing System One Models & Jev: https://typesafe.ai/blog/introducing-system-one-models-and-jev
3. TypeSafe AI — Introduction (primitives): https://docs.typesafe.ai/introduction
4. Evaluating and Benchmarking the System One Model Jev: https://arxiv.org/html/2609.37647
5. Sentient Index Labs — SILT-RP-009: https://sentientindexlabs.com/publications/silt-rp-009
6. Demszky et al. (2020), GoEmotions: https://aclanthology.org/2020.acl-main.372.pdf
7. GoEmotions dataset splits: https://github.com/google-research/google-research/blob/master/goemotions/README.md
8. Google Research blog, GoEmotions: https://research.google/blog/goemotions-a-dataset-for-fine-grained-emotion-classification
9. Mohammad et al. (2018), SemEval-2018 Task 1: https://aclanthology.org/S18-1001.pdf
10. Mohammad & Kiritchenko (2018), Affect in Tweets dataset: https://aclanthology.org/L18-1030.pdf
11. SemEval-2018 Task 1 data card: https://huggingface.co/datasets/araoye01/sem_eval_2018_task_1
12. Troiano, Oberländer & Klinger (2023), crowd-enVENT: https://direct.mit.edu/coli/article/49/1/1/112909/Dimensional-Modeling-of-Emotions-in-Text-with
13. crowd-enVENT modeling repo: https://github.com/sarnthil/crowd-enVent-modeling
14. CLPsych 2025, crowd-enVENT / GPT-4 appraisal annotation: https://aclanthology.org/2025.clpsych-1.1.pdf
15. AppraisePLM, CoNLL 2025: https://aclanthology.org/2025.conll-1.16.pdf
16. SamLowe/roberta-base-go_emotions: https://huggingface.co/SamLowe/roberta-base-go_emotions
17. Horizon-Labs multilingual-emotions-base: https://huggingface.co/Horizon-Labs/multilingual-emotions-base
18. Horizon-Labs multilingual-emotions-small: https://huggingface.co/Horizon-Labs/multilingual-emotions-small
19. AliceYin goemotions-roberta-large-focal-sota: https://huggingface.co/AliceYin/goemotions-roberta-large-focal-sota
20. Hard Emotion Test Evaluation Sets for Language Models (NAACL 2025): https://aclanthology.org/2025.findings-naacl.443.pdf
21. Language Models (Mostly) Do Not Consider Emotion Triggers (NAACL 2024): https://aclanthology.org/2024.naacl-short.51.pdf
22. Systematic review of emotion detection methods (preprint): https://xsci.com/preprint/doi/10.66977/xsci.2610.000g.pdf
23. Ortony, Clore & Collins — Appraisal, value system, intensity: https://www.cambridge.org/core/books/abs/cognitive-structure-of-emotions/appraisal-the-value-system-and-primary-sources-of-intensity/A42C0763DCFB4AF678BF0F26EA422085
24. Clore & Ortony (2013), Psychological Construction in OCC: https://pmc.ncbi.nlm.nih.gov/articles/PMC4243519
25. Gebhard (2005), ALMA: https://alma.dfki.de/papers/aamas05.pdf
26. Gebhard & Kipp (2006), Are computer-generated emotions and moods plausible?: https://alma.dfki.de/papers/iva06.pdf
27. Popescu, Broekens & van Someren (2013), GAMYGDALA: https://ii.tudelft.nl/~joostb/files/Popescu_Broekens_Someren_2013.pdf
28. Sacchi & Dan-Glauser (2025), Big Five, appraisal, reactivity: https://journals.sagepub.com/doi/full/10.1177/00332941251335575
29. Sacchi & Dan-Glauser (2025/2026), integrative review: https://pmc.ncbi.nlm.nih.gov/articles/PMC12758648
30. Individual differences in emotional reactivity (PLOS One, 2026): https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0357470
31. Wenzel et al. (2026), strong vs weak situations: https://journals.sagepub.com/doi/full/10.1177/08902070251409429
32. Marinier & Laird (2007), Computational Modeling of Mood and Feeling from Emotion: https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/marinier_laird_cogsci_2007_computationalmodeling.pdf
33. Associations between cognitive appraisals and emotions (meta-analysis): https://psycnet.apa.org/fulltext/2025-34347-001.html
34. LIRIS-ACCEDE: https://liris-accede.ec-lyon.fr/
35. Datasets Column: Predicting the Emotional Impact of Movies: https://dl.acm.org/doi/fullHtml/10.1145/3310195.3310201
36. Thao et al. (2019), Multimodal Deep Models for Predicting Affective Responses Evoked by Movies: https://openaccess.thecvf.com/content/ICCVW_2019/papers/CVPM/Thao_Multimodal_Deep_Models_for_Predicting_Affective_Responses_Evoked_by_Movies_ICCVW_2019_paper.pdf
37. AttendAffectNet (2021): https://www.mdpi.com/1424-8220/21/24/8356
38. Mazeika et al. (2022), How Would The Viewer Feel?: https://proceedings.neurips.cc/paper_files/paper/2022/hash/75ff01252ab45ce278cb060effce4ca1-Abstract-Datasets_and_Benchmarks.html
39. VCE / V2V dataset repo: https://github.com/hendrycks/emodiversity
40. VEATIC dataset: https://veatic.github.io/
41. Ren et al. (2024), VEATIC (WACV): https://openaccess.thecvf.com/content/WACV2024/papers/Ren_VEATIC_Video-Based_Emotion_and_Affect_Tracking_in_Context_Dataset_WACV_2024_paper.pdf
42. Guo et al. (2017), On Calibration of Modern Neural Networks: http://proceedings.mlr.press/v70/guo17a/guo17a.pdf
43. Desai & Durrett (2020), Calibration of Pre-trained Transformers: https://aclanthology.org/2020.emnlp-main.21.pdf
44. Uncovering the Limits of Text-based Emotion Detection (EMNLP 2021): https://aclanthology.org/2021.findings-emnlp.219.pdf
45. Can Third Parties Read Our Emotions? (ACL 2025): https://aclanthology.org/2025.acl-long.1042.pdf
46. Multilingual Language Models are not Multicultural (WASSA 2023): https://aclanthology.org/2023.wassa-1.19.pdf
47. CULEMO: Cultural Lenses on Emotion (ACL 2025): https://aclanthology.org/2025.acl-long.925.pdf
