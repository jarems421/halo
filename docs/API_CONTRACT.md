# Halo API Contract (v0.1) — backend and web UI

All endpoints are JSON unless noted. Static UI is served at `/`. Errors use `{"detail":"message"}` with HTTP 4xx/5xx.

## GET /api/meta

Returns everything the UI needs to build controls:

```json
{
  "model": {"name": "Halo", "version": "0.1.0", "tagline": "An emotion judgment model and synthetic-person affect simulator"},
  "labels": ["admiration", "..."],
  "label_meta": {"anger": {"blurb": "a perceived wrong or blocked goal", "action": "confront, retaliate, or set a boundary"}},
  "appraisal_dims": [{"id": "pleasantness", "label": "Pleasantness"}],
  "trait_meta": [{"id": "openness", "label": "Openness", "low": "Concrete", "high": "Exploratory"}],
  "value_meta": [{"id": "care", "label": "Care", "hint": "..."}],
  "lenses": [{"id": "descriptive", "label": "Descriptive (no lens)", "blurb": "..."}],
  "relationship_options": [{"id": "stranger", "label": "Stranger"}, {"id": "close", "label": "Close other"}, {"id": "ally", "label": "Ally / teammate"}, {"id": "rival", "label": "Rival"}, {"id": "disliked", "label": "Disliked other"}, {"id": "self", "label": "About the self"}],
  "setting_options": [{"id": "private", "label": "Private"}, {"id": "casual", "label": "Casual"}, {"id": "public", "label": "Public"}, {"id": "work", "label": "Work"}, {"id": "competitive", "label": "Competitive"}],
  "persona_presets": [
    {"id": "balanced", "name": "Mara", "role": "Even keel", "blurb": "...", "traits": {"openness": 55, "conscientiousness": 50, "extraversion": 50, "agreeableness": 55, "neuroticism": 40}, "values": {"care": 60, "fairness": 60, "loyalty": 50, "authority": 40, "sanctity": 35, "liberty": 55}, "expressiveness": 55, "lens": "descriptive", "relationship": "stranger"},
    {"id": "idealist", "name": "Iris", "role": "Sensitive idealist", "...": "..."},
    {"id": "stoic", "name": "Rowan", "role": "Stoic competitor", "...": "..."},
    {"id": "caregiver", "name": "Sena", "role": "Caregiver", "...": "..."},
    {"id": "hothead", "name": "Dax", "role": "Hot-headed rival", "...": "..."},
    {"id": "explorer", "name": "Noor", "role": "Curious explorer", "...": "..."}
  ],
  "examples": {
    "stimulus": [{"title": "Short title", "text": "...", "persona": "idealist", "setting": "casual"}],
    "game": [{"title": "Short title", "blurb": "...", "events": [{"text": "...", "tag": "loot", "seconds": 8}]}],
    "media": [{"title": "Pasted transcript example", "transcript": "..."}]
  }
}
```

Persona object used by all POST endpoints (always send the full object):

```json
{
  "name": "Mara", "preset": "balanced",
  "traits": {"openness": 55, "conscientiousness": 50, "extraversion": 50, "agreeableness": 55, "neuroticism": 40},
  "values": {"care": 60, "fairness": 60, "loyalty": 50, "authority": 40, "sanctity": 35, "liberty": 55},
  "expressiveness": 55, "lens": "descriptive", "relationship": "stranger",
  "mood": {"valence": 0, "arousal": 0}
}
```

`mood` is optional. Values are -100..100; omit it (or send null) to start at the persona's trait-derived baseline. All traits, values, and expressiveness are 0..100 integers.

## POST /api/analyze

Request: `{"text": "I got the job! I can't believe it!", "persona": {...}, "setting": "casual", "seconds_since_prev": 0}`

Response (all numeric fields rounded, every field below present):

```json
{
  "model": "Halo 0.1.0",
  "text": "I got the job! I can't believe it!",
  "text_read": {
    "dominant": "joy",
    "dominant_probability": 0.91,
    "detected": ["joy", "excitement", "gratitude"],
    "top": [{"label": "joy", "probability": 0.91, "percent": 91, "detected": true, "blurb": "...", "action": "savor and celebrate", "is_positive": true, "is_negative": false, "valence": 92, "arousal": 62, "dominance": 55}],
    "probabilities": {"admiration": 0.02, "amusement": 0.01, "anger": 0.0, "...": "all 28 labels"},
    "thresholds": {"admiration": 0.31, "...": "all 28 labels"},
    "core_affect": {"valence": 71, "arousal": 52, "dominance": 36},
    "positive_mass": 0.95, "negative_mass": 0.02,
    "ambivalence": 0.04, "mixed": false,
    "uncertainty": 0.18,
    "alternatives": [{"label": "excitement", "probability": 0.42}, {"label": "gratitude", "probability": 0.22}],
    "surface_cues": ["got", "can't believe", "!!"],
    "style": {"words": 7, "intensity_cue": 0.62, "exclamations": 2, "questions": 0, "i_refs": 1, "you_refs": 0, "social_cues": 0, "norm_cues": 0, "goal_cues": 1},
    "valence_head": 0.84
  },
  "appraisal": {
    "dimensions": [{"id": "pleasantness", "label": "Pleasantness", "value": 91, "raw": 0.91}],
    "highlights": [{"id": "goal_relevance", "label": "Goal relevance", "value": 86}],
    "source": "crowd-enVENT head + persona adjustment"
  },
  "object": {
    "target": "self", "agent": "self", "certainty": 72, "certainty_label": "medium",
    "temporal_focus": "present", "framing": "achievement",
    "note": "Rough surface-cue heuristic, not a full semantic parse."
  },
  "person_response": {
    "name": "Mara",
    "felt": [{"label": "joy", "intensity": 86, "probability": 0.91, "blurb": "...", "action": "savor and celebrate"}],
    "dominant": "joy", "intensity": 86,
    "expressed": [{"label": "joy", "intensity": 66}],
    "expressed_dominant": "joy", "expressed_intensity": 66,
    "suppression": 20,
    "core_affect": {"valence": 76, "arousal": 60, "dominance": 42},
    "ambivalence": {"index": 0.18, "mixed": false, "positive_mass": 0.83, "negative_mass": 0.12},
    "reflective": {
      "stance": "endorsed", "fit": 74, "recalcitrant": false, "label": "Integrated",
      "note": "Joy pulls Mara toward savor and celebrate. It fits the profile's emphasis on liberty and care.",
      "served_values": [{"id": "liberty", "label": "Liberty", "weight": 70}],
      "conflicted_values": [],
      "regulation": "No reflective lens applied."
    },
    "action_tendency": "savor and celebrate",
    "mood_before": {"valence": 3, "arousal": 4, "label": "steady"},
    "mood_after": {"valence": 22, "arousal": 12, "label": "brightening"},
    "baseline_mood": {"valence": 3, "arousal": 4},
    "lens": {"id": "descriptive", "label": "Descriptive (no lens)", "regulation": "No reflective lens applied."}
  },
  "meta": {"latency_ms": 142, "model_version": "0.1.0", "notes": "Estimates expressed and simulated emotion. No content filters."}
}
```

`core_affect` values are -100..100. `dimensions[].value` is 0..100, `raw` is 0..1. `person_response.expressed` lists up to 4 entries. `mood_before/after.valence/arousal` are -100..100. `mood_after` should be stored by the UI as `persona.mood` if the user clicks "carry mood" (optional).

## POST /api/sequence

Request:

```json
{
  "title": "Boss fight loop",
  "mode": "game",
  "setting": "competitive",
  "persona": {...},
  "events": [
    {"text": "You land the final hit and the boss falls.", "tag": "win", "seconds": 0},
    {"text": "The loot chest only drops common gear again.", "tag": "loot", "seconds": 12}
  ]
}
```

`events` has 1..30 items (the UI allows 1..30; 2+ is the practical minimum for an arc). `seconds` is elapsed time since the previous event (first event is time 0). `tag` is an optional short label.

Response:

```json
{
  "title": "Boss fight loop", "mode": "game", "persona": {"name": "Dax", "role": "Hot-headed rival", "lens": "descriptive"},
  "arc": [{
    "index": 0, "t": 0, "text": "...", "tag": "win",
    "dominant": "pride", "intensity": 72,
    "valence": 58, "arousal": 52,
    "fun": 61, "tension": 34, "frustration": 4, "satisfaction": 68, "curiosity": 12,
    "mood_valence": 27, "mood_arousal": 19,
    "expressed_intensity": 53, "reflective_stance": "endorsed",
    "top": [{"label": "pride", "intensity": 72}, {"label": "joy", "intensity": 44}],
    "ambivalence": 0.12
  }],
  "summary": {
    "events": 8, "avg_fun": 44, "peak_fun": 80, "peak_fun_index": 0,
    "avg_tension": 38, "peak_frustration": 67, "peak_frustration_index": 2,
    "avg_satisfaction": 41, "avg_valence": 14, "avg_arousal": 34, "emotional_range": 46,
    "ending_mood": {"valence": -8, "arousal": 6, "label": "worn down"},
    "shape": "Tense climb, then relief",
    "signals": [{"type": "warning", "title": "Frustration streak", "detail": "Frustration stayed above 55 for 2 events in a row."}],
    "verdict": "One or two sentences describing the emotional arc. No moral score."
  },
  "peaks": {
    "happiest": {"index": 0, "t": 0, "dominant": "pride", "value": 61},
    "hardest": {"index": 2, "t": 20, "dominant": "anger", "value": 67},
    "most_intense": {"index": 0, "t": 0, "dominant": "pride", "value": 72}
  }
}
```

`signals[].type` is one of `good`, `warning`, `info`. `peaks.*` may be `null` only if events is empty (not allowed).

## POST /api/media

Multipart form: `file` (video or audio), `persona` (JSON string), `setting` (optional string, default `casual`). Limits: 80 MB. Supported: mp4, webm, mov, mkv, mp3, wav, m4a, ogg, flac.

Response:

```json
{
  "filename": "pitch.mp4", "duration_sec": 38.2, "size_mb": 4.2,
  "transcript": "full text...",
  "segments": [{"start": 0.0, "end": 6.4, "text": "..."}],
  "analysis": {"arc": "...same shape as /api/sequence, entries also have start/end...", "summary": {}, "peaks": {}},
  "media": {"transcription_model": "faster-whisper tiny.en", "scope": "Speech track only (words and timing). No face, motion, music-semantic, or scene understanding."},
  "notes": "Halo transcribes the speech track and treats each time window as an emotional event for the selected audience profile. Silent and music-only videos return an error."
}
```

Errors: 422 with clear `detail` if no speech is detected or media cannot be decoded.

## GET /api/report

Returns `{"emotion": {...}, "appraisal": {...}, "intensity": {...}, "valence": {...}}` — the contents of `models/*_report.json`.

Key fields the UI uses:

- `emotion.test.summary`: `{"nano": {"macro_f1_at_05","macro_f1_tuned","macro_ap","ece_raw"}, "mini": {...}, "ensemble": {...}}`
- `emotion.test.ensemble_final`: `{macro_f1, micro_f1, weighted_f1, samples_f1, macro_ap, ece, brier, macro_f1_ci95, per_label: [{emotion, f1, precision, recall, support, threshold, average_precision}]}`
- `emotion.dataset`: `{name, train, dev, test, source}`
- `emotion.config`: ensemble weights, temperatures, thresholds
- `appraisal.test_mean_pearson_r`, `appraisal.per_dimension`
- `intensity.targets.{anger,fear,joy,sadness}.test_pearson_r`, `intensity.head.test_mean_pearson_r`, `intensity.external_goemotions_check`
- `valence.test_pearson_r`

## GET /api/evidence

```json
{
  "hypotheses": [{"id": "P1", "text": "Emotion is a profile, not a scalar or single label."}],
  "philosophy": {"emotions": "One-paragraph summary...", "morality": "One-paragraph summary..."},
  "sources": [{"label": "GoEmotions (Demszky et al., 2020)", "url": "https://aclanthology.org/2020.acl-main.372.pdf"}],
  "limitations": ["Short factual limits, e.g. GoEmotions is English Reddit text; media analysis uses the speech track only."],
  "artifacts": [{"path": "docs/research_notes.md", "label": "Research and evidence notes"}, {"path": "docs/philosophy_hypotheses.md", "label": "Pre-training philosophical hypotheses"}]
}
```

## Frontend brief (files: web/index.html, web/styles.css, web/app.js)

- Product name **Halo**. Do not call it Sylva. No content filters, moderation banners, or moralizing copy. A short technical footer line such as "Halo estimates expressed or evoked emotion; it does not read minds." is fine.
- Visual direction: "editorial science instrument" — warm paper background (#f4efe6), near-black ink (#171714), vermilion accent (#e8532b), deep teal (#155e63), saffron (#d9a441), muted sage. Display serif for headlines (e.g. Instrument Serif or Fraunces from Google Fonts with Georgia fallback), clean sans for UI (DM Sans/Inter with system fallback), monospace for numbers. Strong typographic hierarchy, generous whitespace, thin rules, card borders, subtle paper grain (CSS only). Avoid generic purple gradients, neon dark dashboards, emoji-heavy headings.
- Layout: sticky top bar with ring mark + HALO wordmark and four tabs: **Read a moment**, **Game loop**, **Media**, **Science**. Right side: status chip "v0.1 · live" (from /api/health or fixed after ping). Main max-width ~1240px. Fully responsive down to 380px.
- Shared "person" bar across Read / Game / Media: horizontal preset cards (initials avatar, name, role), selected state; expandable "Tune this person" disclosure with Big Five sliders, six value sliders, expressiveness slider, lens select, relationship select, current mood (two sliders, optional) and reset. All sliders must send the persona object on the next request. Keep it compact and usable.
- **Read a moment**: two-column desktop: left input card (large textarea, example chips, setting select, Analyze button, small "seconds since last event" optional) ; right or below results. Results: big dominant-emotion read card with confidence and core-affect VAD bars; top-8 emotion probability bars; mixed-feeling/ambivalence meter; appraisal top highlights + "All 21 dimensions" disclosure; object/frame chips; then **Person response** section with felt list (intensity bars), felt-vs-expressed bars, reflective stance card (fit meter, recalcitrant flag, note, served/conflicted values, lens regulation), mood before → after, action tendency. Loading state, empty state with guidance, visible error state. "Carry this mood →" button updates persona mood from mood_after.
- **Game loop**: editable event list (rows with drag-free up/down or add/remove, text input, tag, seconds), 2-3 built-in loop presets, persona bar, Run button. Results: inline SVG multi-line arc chart (Valence, Arousal, Fun, Tension, Frustration) with x = time, hover/tap details optional; summary metric tiles; signals; peaks; event cards in a horizontal/vertical timeline. No backend endpoint other than /api/sequence.
- **Media**: dropzone for video/audio upload (click or drag), persona bar, setting select, Analyze button with progress text; results show scope note, transcript with timestamped segments, arc chart + summary signals + peak moments reusing the arc renderer. Also a "Paste a script instead" textarea mode: split text into 4-8 chunks by sentence on the client, call /api/sequence with mode "content" and events with 8s gaps, label it "speech/script content only". Handle 422 errors cleanly.
- **Science**: fetch /api/report and /api/evidence. Show three headline stat cards (held-out macro-F1 for ensemble, ECE, auxiliary mean r), comparison bars for Nano / MiniLM head / Ensemble (at 0.5 and tuned), per-label F1 table sorted by F1 (label, F1, support), calibration/ECE explanation in plain words, auxiliary head results (intensity per emotion, valence, appraisal mean r), the 12 philosophical hypotheses as numbered cards, philosophy summaries, limitations, artifact links (relative paths like docs/...; plain text or GitHub-friendly), and source links.
- No frameworks, no build step: vanilla JS modules or one app.js, all charts hand-built with HTML/CSS/SVG. No external dependencies except optional Google Fonts. Use semantic HTML, accessible labels/buttons, keyboard-focus styles. Avoid innerHTML with unescaped API text: use an esc() helper.
- The backend returns fields exactly as documented above. If a field is missing, degrade gracefully (show "—").
