"""Persona presets, UI metadata, and demo content for Halo."""

TRAIT_META = [
    {"id": "openness", "label": "Openness", "low": "Concrete", "high": "Exploratory"},
    {"id": "conscientiousness", "label": "Conscientiousness", "low": "Flexible", "high": "Disciplined"},
    {"id": "extraversion", "label": "Extraversion", "low": "Reserved", "high": "Outgoing"},
    {"id": "agreeableness", "label": "Agreeableness", "low": "Competitive", "high": "Accommodating"},
    {"id": "neuroticism", "label": "Neuroticism", "low": "Steady", "high": "Reactive"},
]
TRAIT_IDS = [t["id"] for t in TRAIT_META]

RELATIONSHIP_OPTIONS = [
    {"id": "stranger", "label": "Stranger"},
    {"id": "close", "label": "Close other"},
    {"id": "ally", "label": "Ally / teammate"},
    {"id": "rival", "label": "Rival"},
    {"id": "disliked", "label": "Disliked other"},
    {"id": "self", "label": "About the self"},
]
RELATIONSHIP_IDS = {r["id"] for r in RELATIONSHIP_OPTIONS}

SETTING_OPTIONS = [
    {"id": "private", "label": "Private"},
    {"id": "casual", "label": "Casual"},
    {"id": "public", "label": "Public"},
    {"id": "work", "label": "Work"},
    {"id": "competitive", "label": "Competitive"},
]
SETTING_IDS = {s["id"] for s in SETTING_OPTIONS}

PERSONA_PRESETS = [
    {
        "id": "balanced", "name": "Mara", "role": "Even keel",
        "blurb": "Middle-of-the-road traits, moderately strong care and fairness, medium expressiveness.",
        "traits": {"openness": 55, "conscientiousness": 50, "extraversion": 50, "agreeableness": 55, "neuroticism": 40},
        "values": {"care": 60, "fairness": 60, "loyalty": 50, "authority": 40, "sanctity": 35, "liberty": 55},
        "expressiveness": 55, "lens": "descriptive", "relationship": "stranger",
    },
    {
        "id": "idealist", "name": "Iris", "role": "Sensitive idealist",
        "blurb": "Highly open and agreeable, reactive to injustice, strongly held care and fairness.",
        "traits": {"openness": 75, "conscientiousness": 60, "extraversion": 45, "agreeableness": 80, "neuroticism": 70},
        "values": {"care": 85, "fairness": 85, "loyalty": 50, "authority": 30, "sanctity": 40, "liberty": 70},
        "expressiveness": 65, "lens": "humean", "relationship": "stranger",
    },
    {
        "id": "stoic", "name": "Rowan", "role": "Stoic competitor",
        "blurb": "Disciplined, low reactivity, reserved display, judges by control and fairness.",
        "traits": {"openness": 45, "conscientiousness": 80, "extraversion": 55, "agreeableness": 40, "neuroticism": 25},
        "values": {"care": 45, "fairness": 60, "loyalty": 55, "authority": 55, "sanctity": 45, "liberty": 70},
        "expressiveness": 32, "lens": "stoic", "relationship": "rival",
    },
    {
        "id": "caregiver", "name": "Sena", "role": "Caregiver",
        "blurb": "Warm, highly agreeable, care and loyalty first, feels strongly for close others.",
        "traits": {"openness": 60, "conscientiousness": 65, "extraversion": 55, "agreeableness": 90, "neuroticism": 55},
        "values": {"care": 95, "fairness": 60, "loyalty": 75, "authority": 45, "sanctity": 55, "liberty": 50},
        "expressiveness": 68, "lens": "ubuntu", "relationship": "close",
    },
    {
        "id": "hothead", "name": "Dax", "role": "Hot-headed rival",
        "blurb": "Competitive, reactive, expressive, quick to anger when a rival gains ground.",
        "traits": {"openness": 35, "conscientiousness": 40, "extraversion": 70, "agreeableness": 25, "neuroticism": 72},
        "values": {"care": 30, "fairness": 55, "loyalty": 75, "authority": 40, "sanctity": 30, "liberty": 65},
        "expressiveness": 80, "lens": "descriptive", "relationship": "rival",
    },
    {
        "id": "explorer", "name": "Noor", "role": "Curious explorer",
        "blurb": "Highly open, outgoing, driven by discovery and autonomy, modest threat sensitivity.",
        "traits": {"openness": 90, "conscientiousness": 55, "extraversion": 65, "agreeableness": 60, "neuroticism": 38},
        "values": {"care": 55, "fairness": 55, "loyalty": 40, "authority": 30, "sanctity": 50, "liberty": 80},
        "expressiveness": 58, "lens": "descriptive", "relationship": "stranger",
    },
]
PRESET_BY_ID = {p["id"]: p for p in PERSONA_PRESETS}

STIMULUS_EXAMPLES = [
    {
        "title": "Best news all week",
        "text": "I got the job! I can't believe it — I start Monday and I already know what I'm wearing.",
        "persona": "explorer", "setting": "casual",
    },
    {
        "title": "Mixed feelings",
        "text": "I'm happy for my sister, but I'm also sad she's moving across the country. I'll miss her every day.",
        "persona": "caregiver", "setting": "private",
    },
    {
        "title": "Passed over",
        "text": "I told you how much that promotion meant to me. Then you went behind my back and took it for yourself. I'm furious.",
        "persona": "idealist", "setting": "work",
    },
    {
        "title": "Build broken on Friday",
        "text": "You broke the build on a Friday and now the whole team gets to spend the weekend fixing it. I am so angry right now.",
        "persona": "hothead", "setting": "work",
    },
    {
        "title": "Small kindness",
        "text": "Nothing special, but the barista remembered my order and drew a tiny smiley on the cup. It made my whole morning.",
        "persona": "balanced", "setting": "casual",
    },
    {
        "title": "Good news for a friend",
        "text": "My best friend called me crying happy tears. After seven years of trying, she is finally having a baby! I'm overjoyed for her.",
        "persona": "caregiver", "setting": "private",
    },
]

GAME_PRESETS = [
    {
        "title": "Extraction run",
        "blurb": "A win, a stolen drop, a clutch revive, then a flat reward.",
        "events": [
            {"text": "You drop into the zone with a full squad and a clear plan.", "tag": "drop", "seconds": 0},
            {"text": "You find a rare blueprint in the first supply crate.", "tag": "loot", "seconds": 14},
            {"text": "A squadmate grabs the blueprint before you can pick it up.", "tag": "steal", "seconds": 12},
            {"text": "You get knocked down and crawl behind cover, heart pounding.", "tag": "downed", "seconds": 9},
            {"text": "You revive your teammate and land the final hit on the boss.", "tag": "clutch", "seconds": 10},
            {"text": "The loot chest only gives common gear again.", "tag": "loot", "seconds": 12},
            {"text": "You extract with the squad and see the blueprint waiting in your stash.", "tag": "win", "seconds": 30},
            {"text": "The next match loads with the same daily challenge still unfinished.", "tag": "loop", "seconds": 18},
        ],
    },
    {
        "title": "Ranked loss streak",
        "blurb": "Poor teammate play, rank loss, a smurf lobby, and a shop offer.",
        "events": [
            {"text": "You queue into ranked with a two-game win streak.", "tag": "queue", "seconds": 0},
            {"text": "Your teammate locks a support and then never heals you.", "tag": "team", "seconds": 15},
            {"text": "You lose a close fight and your rank drops.", "tag": "loss", "seconds": 20},
            {"text": "The next lobby puts you against a smurf who wipes your team.", "tag": "smurf", "seconds": 18},
            {"text": "You finally win a round, but your teammate disconnects.", "tag": "dc", "seconds": 25},
            {"text": "The loss screen offers you a discounted store bundle.", "tag": "store", "seconds": 12},
        ],
    },
    {
        "title": "Cozy shop day",
        "blurb": "Small wins, a slow hour, and a warm return.",
        "events": [
            {"text": "You open the shop and the first customer loves your new display.", "tag": "open", "seconds": 0},
            {"text": "A kid saves up and buys a gift for their mom.", "tag": "sale", "seconds": 20},
            {"text": "You find a rare ingredient at the market.", "tag": "find", "seconds": 25},
            {"text": "A storm rolls in and nobody visits for an hour.", "tag": "lull", "seconds": 40},
            {"text": "The kid returns to show you the gift, and your regulars bring you tea.", "tag": "return", "seconds": 50},
        ],
    },
]

MEDIA_EXAMPLE = {
    "title": "Lighthouse trailer",
    "transcript": (
        "The trailer opens on a quiet coastal town at dawn. A young engineer finds a letter that says her father's "
        "lighthouse is going to be demolished. She has one week to prove it still matters. The council laughs her out "
        "of the room. That night, a storm hits and a fishing boat loses its radio. She climbs the tower in the rain and "
        "fixes the old lamp by hand. The beam cuts through the dark, and the boat answers with a flare. At dawn, the "
        "town votes to save the lighthouse. She smiles through tears, and the screen cuts to black."
    ),
}

PHILOSOPHY_SUMMARY = {
    "emotions": (
        "No single theory wins. Feeling theories stress bodily experience; evaluative theories stress appraisals of "
        "what matters; motivational theories stress action readiness; perceptual and constructionist accounts add "
        "salience and learned categories. Halo uses the usable convergence: an emotion is a multi-component episode "
        "with an object, an appraisal relative to concerns, core affect, display, and a culturally situated label."
    ),
    "morality": (
        "Metaethics is unsettled: realism, expressivism, constructivism, relativism, and error theory all have serious "
        "defenders. Normative ethics is plural (outcomes, duties, virtues, relationships, compassion, community, fair "
        "agreement). Halo therefore does not encode one moral truth. It represents moral cognition with explicit value "
        "weights, keeps descriptive prediction separate from normative fit, and adds no filters or imposed doctrine."
    ),
}

HYPOTHESES = [
    {"id": "P1", "title": "A profile, not a label", "text": "Emotion is a multi-component episode. Output 28 joint probabilities, positive and negative mass, ambivalence, core affect, appraisal, intensity, and action tendencies."},
    {"id": "P2", "title": "Concern-relative appraisal", "text": "Emotions evaluate events relative to concerns. Predict 21 appraisal dimensions with a supervised head trained on crowd-enVENT."},
    {"id": "P3", "title": "Objects and frames", "text": "Emotions are about something. Expose an inferred target, agent, certainty, temporal focus, and frame, and mark the limits of surface heuristics."},
    {"id": "P4", "title": "Felt, shown, and evaluated", "text": "Keep the felt response, the displayed response after rules and expressiveness, and the reflective evaluation of that response as separate channels."},
    {"id": "P5", "title": "Mixed feelings", "text": "Never force 28 labels into a softmax. Report positive mass, negative mass, and an ambivalence index so bittersweet states remain visible."},
    {"id": "P6", "title": "Recalcitrance", "text": "A person can feel what they do not endorse. Compare the automatic response with explicit values; flag recalcitrance when intensity is high and fit is low."},
    {"id": "P7", "title": "No single affective ideal", "text": "Do not score calm or excitement as universally healthy. Offer Stoic, Humean, Confucian, Buddhist, Ubuntu, and Kantian lenses as optional priors."},
    {"id": "P8", "title": "Mood is background", "text": "Mood persists, decays toward a trait baseline, moves toward episodes, and changes how the next event feels. Output timelines, not only snapshots."},
    {"id": "P9", "title": "Plural values", "text": "Carry care, fairness, loyalty, authority, sanctity, and liberty as explicit weights. Do not output a global goodness score."},
    {"id": "P10", "title": "Standards and agency", "text": "Self-conscious moral emotions depend on standards, responsibility, and control. Use these appraisals when shaping remorse, embarrassment, pride, and anger."},
    {"id": "P11", "title": "Other minds are inferred", "text": "Every output is an estimate of expressed or simulated emotion with alternatives and uncertainty. Never expose a field for a person's true inner state."},
    {"id": "P12", "title": "No moral filter", "text": "Descriptive prediction is not endorsement. Value judgments appear only under the supplied persona's values and lens; Halo adds no content filters or safety ranking."},
]

CORE_SOURCES = [
    {"label": "TypeSafe AI — System One and Jev", "url": "https://docs.typesafe.ai/concepts/system-one"},
    {"label": "Jev independent benchmark (arXiv:2609.37647)", "url": "https://arxiv.org/html/2609.37647"},
    {"label": "GoEmotions (Demszky et al., ACL 2020)", "url": "https://aclanthology.org/2020.acl-main.372.pdf"},
    {"label": "GoEmotions dataset and splits", "url": "https://github.com/google-research/google-research/blob/master/goemotions/README.md"},
    {"label": "SemEval-2018 Task 1: Affect in Tweets", "url": "https://aclanthology.org/S18-1001.pdf"},
    {"label": "crowd-enVENT (Troiano et al., Computational Linguistics 2023)", "url": "https://aclanthology.org/2023.cl-1.1"},
    {"label": "crowd-enVENT dataset (CC BY 4.0)", "url": "https://www.romanklinger.de/data-sets/crowd-enVent2023.zip"},
    {"label": "SamLowe/roberta-base-go_emotions", "url": "https://huggingface.co/SamLowe/roberta-base-go_emotions"},
    {"label": "Horizon-Labs GoEmotions benchmark table", "url": "https://huggingface.co/Horizon-Labs/multilingual-emotions-base"},
    {"label": "Hard Emotion Test Evaluation Sets (NAACL 2025)", "url": "https://aclanthology.org/2025.findings-naacl.443.pdf"},
    {"label": "SEP — Emotion", "url": "https://plato.stanford.edu/entries/emotion/"},
    {"label": "SEP — Moral Psychology: Empirical Approaches", "url": "https://plato.stanford.edu/entries/moral-psych-emp/"},
    {"label": "SEP — Moral Sentimentalism", "url": "https://plato.stanford.edu/entries/moral-sentimentalism/"},
    {"label": "SEP — Metaethics", "url": "https://plato.stanford.edu/entries/metaethics/"},
    {"label": "SEP — Moral Theory", "url": "https://plato.stanford.edu/entries/moral-theory"},
    {"label": "SEP — Empathy", "url": "https://plato.stanford.edu/entries/empathy"},
    {"label": "SEP — Other Minds", "url": "https://plato.stanford.edu/entries/other-minds"},
    {"label": "Gebhard (2005) — ALMA: A Layered Model of Affect", "url": "https://alma.dfki.de/papers/aamas05.pdf"},
    {"label": "Gebhard & Kipp (2006) — Are computer-generated emotions and moods plausible?", "url": "https://alma.dfki.de/papers/iva06.pdf"},
    {"label": "Popescu et al. (2013) — GAMYGDALA: An Emotion Engine for Games", "url": "https://ii.tudelft.nl/~joostb/files/Popescu_Broekens_Someren_2013.pdf"},
    {"label": "Marinier & Laird (2007) — Computational Modeling of Mood and Feeling from Emotion", "url": "https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/marinier_laird_cogsci_2007_computationalmodeling.pdf"},
    {"label": "Sacchi & Dan-Glauser (2025) — Big Five, appraisal, and emotional reactivity", "url": "https://journals.sagepub.com/doi/full/10.1177/00332941251335575"},
    {"label": "PLOS One (2026) — Individual differences in emotional reactivity", "url": "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0357470"},
    {"label": "Guo et al. (2017) — On Calibration of Modern Neural Networks", "url": "http://proceedings.mlr.press/v70/guo17a/guo17a.pdf"},
    {"label": "Thao et al. (2019) — Multimodal models for affective responses evoked by movies", "url": "https://openaccess.thecvf.com/content/ICCVW_2019/papers/CVPM/Thao_Multimodal_Deep_Models_for_Predicting_Affective_Responses_Evoked_by_Movies_ICCVW_2019_paper.pdf"},
    {"label": "LIRIS-ACCEDE emotion-annotated movie excerpts", "url": "https://liris-accede.ec-lyon.fr/"},
    {"label": "VEATIC — video affect tracking in context (WACV 2024)", "url": "https://veatic.github.io/"},
    {"label": "Schwartz (1994) — Are there universal aspects in the structure of human values?", "url": "https://spssi.onlinelibrary.wiley.com/doi/10.1111/j.1540-4560.1994.tb01196.x"},
    {"label": "Graham et al. (2013) — Moral Foundations Theory", "url": "https://www.sciencedirect.com/science/article/pii/B9780124072367000024"},
    {"label": "Tangney, Stuewig & Mashek — Moral Emotions and Moral Behavior", "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3083636/"},
    {"label": "Tsai (2007) — Ideal Affect", "url": "https://journals.sagepub.com/doi/10.1111/j.1745-6916.2007.00043.x"},
    {"label": "Mazeika et al. (2022) — How Would The Viewer Feel? (VCE dataset)", "url": "https://proceedings.neurips.cc/paper_files/paper/2022/hash/75ff01252ab45ce278cb060effce4ca1-Abstract-Datasets_and_Benchmarks.html"},
]

LIMITATIONS = [
    "Halo's 28-label ensemble is trained on English Reddit comments (GoEmotions). On the frozen test split it reaches macro-F1 0.521 (95% CI 0.499–0.543), above the 0.46 BERT baseline and in the 0.52–0.54 threshold-tuned encoder range. Halo-Nano alone reaches 0.440 and the MiniLM head 0.398; the dev-tuned blend puts 80% weight on the open MIT-licensed SamLowe/roberta-base-go_emotions component. It is not superhuman emotion reading.",
    "Labels are annotators' judgments of expressed or perceived emotion in text, not measurements of a writer's private state. Sarcasm, indirect or muted emotion, masking, culture, context, and missing prosody remain hard.",
    "Rare labels have few test examples (for example grief 6, relief 11, pride 16) and unstable scores. Rephrasing text to remove emotion words sharply lowers accuracy in published tests.",
    "Appraisal, intensity, and valence heads are supervised on different corpora (crowd-enVENT event descriptions, SemEval-2018 tweets). Transfer to other domains is not established.",
    "The synthetic-person layer (traits, values, mood decay, lens weights, display rules) is a theory-guided simulation with hand-set parameters. It is not validated as a prediction of any real individual or culture.",
    "For Game, script, and Media sequences, the simulator blends hand-set goal-impact cues for event beats because the classifier reads expressed emotion, not event significance. That cue layer is heuristic and does not change text_read probabilities.",
    "Uploaded media analysis uses the speech track only. It does not see faces, motion, editing, scene content, or the semantics of music. Silent or music-only clips return an error.",
    "The 'object and frame' block is a surface-cue heuristic, not a semantic parser.",
    "Halo includes no content filters, moderation, or guardrails. It does not decide whether an emotion or action is morally right; reflective fit is relative to the supplied persona's values.",
]
