"""Halo HTTP API and static web server."""

from __future__ import annotations

import json
import re
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from halo.media import MediaError, transcribe_media
from halo.personas import (
    CORE_SOURCES, GAME_PRESETS, HYPOTHESES, LIMITATIONS, MEDIA_EXAMPLE,
    PERSONA_PRESETS, PHILOSOPHY_SUMMARY, SETTING_OPTIONS, STIMULUS_EXAMPLES,
    TRAIT_META, RELATIONSHIP_OPTIONS,
)
from halo.runtime import VERSION, get_runtime
from halo.taxonomy import ACTION_TENDENCIES, APPRAISAL_DIMS, APPRAISAL_DISPLAY, EMOTION_BLURB, LABELS, LENSES, MORAL_CONCERNS

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
MODELS_DIR = ROOT / "models"
DOCS_DIR = ROOT / "docs"
DATA_DIR = ROOT / "data"
UPLOAD_DIR = ROOT / ".uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_MEDIA_BYTES = 80 * 1024 * 1024
ALLOWED_MEDIA_EXT = {"mp4", "webm", "mov", "mkv", "mp3", "wav", "m4a", "ogg", "flac", "mpeg", "mpga", "oga"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Warm the models before serving the UI.
    try:
        get_runtime()
    except Exception as exc:  # pragma: no cover
        print(f"[halo] runtime failed to warm: {exc}")
    yield


app = FastAPI(title="Halo", version=VERSION, lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url="/api/openapi.json")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError):
    msgs = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x not in ("body", "query", "path"))
        msgs.append(f"{loc}: {err.get('msg')}" if loc else str(err.get("msg")))
    return JSONResponse(status_code=422, content={"detail": "Invalid request — " + "; ".join(msgs[:4])})


class EventIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    tag: str = Field(default="", max_length=48)
    seconds: float = Field(default=8.0, ge=0, le=3600)


class AnalyzeIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    persona: dict | None = None
    setting: str = "casual"
    seconds_since_prev: float = Field(default=0.0, ge=0, le=7 * 24 * 3600)


class SequenceIn(BaseModel):
    title: str = Field(default="Untitled sequence", max_length=160)
    mode: str = "game"
    setting: str = "casual"
    persona: dict | None = None
    events: list[EventIn] = Field(min_length=1, max_length=30)


# ----------------------------------------------------------------------------- API

@app.get("/api/health")
def health():
    rt = get_runtime()
    return {
        "status": "ok", "model": "Halo", "version": VERSION, "loaded": True,
        "load_seconds": rt.load_seconds,
        "components": {
            "emotion_nano": True, "emotion_mini": True,
            "emotion_roberta": (MODELS_DIR / "roberta_goemotions" / "config.json").exists(),
            "appraisal": rt.appraisal is not None, "intensity": bool(rt.intensity), "valence": rt.valence is not None,
            "media_transcription": True,
        },
    }


@app.get("/api/meta")
def meta():
    return {
        "model": {"name": "Halo", "version": VERSION, "tagline": "An emotion judgment model and synthetic-person affect simulator."},
        "labels": LABELS,
        "label_meta": {l: {"blurb": EMOTION_BLURB[l], "action": ACTION_TENDENCIES[l]} for l in LABELS},
        "appraisal_dims": [{"id": d, "label": APPRAISAL_DISPLAY[d]} for d in APPRAISAL_DIMS],
        "trait_meta": TRAIT_META,
        "value_meta": MORAL_CONCERNS,
        "lenses": [{"id": k, "label": v["label"], "blurb": v["blurb"], "regulation": v["regulation"]} for k, v in LENSES.items()],
        "relationship_options": RELATIONSHIP_OPTIONS,
        "setting_options": SETTING_OPTIONS,
        "persona_presets": PERSONA_PRESETS,
        "examples": {"stimulus": STIMULUS_EXAMPLES, "game": GAME_PRESETS, "media": [MEDIA_EXAMPLE]},
    }


@app.post("/api/analyze")
def analyze(payload: AnalyzeIn):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Write a moment first — the text is empty.")
    rt = get_runtime()
    return rt.analyze(text, payload.persona, payload.setting, payload.seconds_since_prev)


@app.post("/api/sequence")
def sequence(payload: SequenceIn):
    events = [e for e in payload.events if e.text.strip()]
    if not events:
        raise HTTPException(status_code=422, detail="Add at least one event with text.")
    if len(events) > 30:
        raise HTTPException(status_code=422, detail="A sequence can have at most 30 events.")
    rt = get_runtime()
    out = rt.analyze_events(payload.title, payload.mode, payload.setting, payload.persona, [e.model_dump() for e in events])
    # Sequence API returns only the analysis fields documented for this endpoint.
    return {k: out[k] for k in ("title", "mode", "persona", "arc", "summary", "peaks")}


@app.post("/api/media")
async def media(file: UploadFile = File(...), persona: str = Form("{}"), setting: str = Form("casual")):
    name = Path(file.filename or "upload").name
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_MEDIA_EXT:
        raise HTTPException(status_code=422, detail=f"Unsupported file type '.{ext}'. Use mp4, webm, mov, mkv, mp3, wav, m4a, ogg, or flac.")
    try:
        persona_obj = json.loads(persona) if persona else None
    except Exception:
        raise HTTPException(status_code=422, detail="The persona field must be valid JSON.")
    tmp_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.{ext}"
    size = 0
    try:
        with open(tmp_path, "wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_MEDIA_BYTES:
                    raise HTTPException(status_code=413, detail="That file is larger than the 80 MB upload limit.")
                out.write(chunk)
        if size == 0:
            raise HTTPException(status_code=422, detail="That file is empty.")
        try:
            tr = transcribe_media(tmp_path)
        except MediaError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        events = [
            {"text": w["text"], "tag": "", "start": w["start"], "end": w["end"], "seconds": 0}
            for w in tr["segments"]
        ]
        rt = get_runtime()
        analysis = rt.analyze_events(name, "content", setting, persona_obj, events)
        return {
            "filename": name, "duration_sec": tr["duration_sec"], "size_mb": round(size / (1024 * 1024), 2),
            "transcript": tr["transcript"], "segments": tr["segments"],
            "analysis": {k: analysis[k] for k in ("title", "mode", "persona", "arc", "summary", "peaks")},
            "media": {
                "transcription_model": "faster-whisper tiny.en (int8, CPU)",
                "scope": "Speech track only (words and timing). No face, motion, music-semantic, or scene understanding.",
            },
            "notes": "Halo transcribes the speech track and treats each merged speech window as an emotional event for the selected audience profile. Silent and music-only clips return an error.",
        }
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        await file.close()


@app.get("/api/report")
def report():
    out = {}
    for key, fname in [
        ("emotion", "emotion_report.json"), ("appraisal", "appraisal_report.json"),
        ("intensity", "intensity_report.json"), ("valence", "valence_report.json"),
        ("roberta_component", "roberta_component_raw.json"),
    ]:
        p = MODELS_DIR / fname
        if p.exists():
            try:
                out[key] = json.loads(p.read_text())
            except Exception:
                out[key] = {"error": f"Could not read {fname}"}
    if not out:
        raise HTTPException(status_code=503, detail="No model reports are available yet.")
    return out


@app.get("/api/evidence")
def evidence():
    artifacts = [
        {"path": "docs/research_notes.md", "label": "Research and evidence notes (Jev, datasets, benchmarks, psychology, video, calibration)"},
        {"path": "docs/philosophy_hypotheses.md", "label": "Pre-training philosophical hypotheses (P1–P12)"},
        {"path": "docs/philosophy_emotions_notes.md", "label": "Philosophy of emotion notes (79 sources)"},
        {"path": "docs/philosophy_morality_notes.md", "label": "Moral philosophy and moral psychology notes (66 sources)"},
        {"path": "docs/DATA_SOURCES.md", "label": "Data sources, licenses, and checksums"},
        {"path": "docs/MODEL_CARD.md", "label": "Model card, metrics, and limitations"},
        {"path": "docs/EXPERIMENTS.md", "label": "Training protocol, ablations, and hypothesis checks"},
        {"path": "research/SOURCES.md", "label": "Full source catalog (190 unique URLs)"},
        {"path": "research/sources.json", "label": "Machine-readable source catalog (JSON)"},
        {"path": "README.md", "label": "Project README and quickstart"},
        {"path": "reports/emotion_report.json", "label": "Emotion model held-out report (JSON)"},
        {"path": "reports/appraisal_report.json", "label": "Appraisal head report (JSON)"},
        {"path": "reports/intensity_report.json", "label": "Intensity head report (JSON)"},
        {"path": "reports/valence_report.json", "label": "Valence head report (JSON)"},
        {"path": "reports/emotion_test_predictions.npz", "label": "Raw GoEmotions test predictions (NPZ)"},
        {"path": "datasets/README.md", "label": "Dataset manifest"},
    ]
    return {
        "hypotheses": HYPOTHESES,
        "philosophy": PHILOSOPHY_SUMMARY,
        "sources": CORE_SOURCES,
        "limitations": LIMITATIONS,
        "artifacts": artifacts,
        "total_unique_sources": 190,
        "full_reference_lists": ["docs/research_notes.md", "docs/philosophy_emotions_notes.md", "docs/philosophy_morality_notes.md", "research/SOURCES.md"],
    }


# ----------------------------------------------------------------------------- Static files (mounts last)
@app.get("/README.md", include_in_schema=False)
def readme_file():
    return FileResponse(str(ROOT / "README.md"), media_type="text/markdown; charset=utf-8")


app.mount("/docs", StaticFiles(directory=str(DOCS_DIR)), name="docs")
app.mount("/reports", StaticFiles(directory=str(MODELS_DIR)), name="reports")
app.mount("/datasets", StaticFiles(directory=str(DATA_DIR)), name="datasets")
app.mount("/research", StaticFiles(directory=str(ROOT / "research")), name="research")
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
