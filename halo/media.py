"""Speech-track transcription and windowing for Halo media analysis."""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import threading

import numpy as np

_MODEL = None
_MODEL_LOCK = threading.Lock()
MAX_DURATION_SEC = 300.0
FFPROBE_CANDIDATES = ["ffprobe", "/usr/local/bin/ffprobe", "/usr/bin/ffprobe"]
FFMPEG_CANDIDATES = ["ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]


class MediaError(Exception):
    """User-facing media processing error."""


def _model_dir():
    from pathlib import Path
    return Path(__file__).resolve().parents[1] / "models" / "whisper"


def _get_model():
    global _MODEL
    if _MODEL is None:
        with _MODEL_LOCK:
            if _MODEL is None:
                from faster_whisper import WhisperModel
                _MODEL = WhisperModel(
                    "tiny.en", device="cpu", compute_type="int8",
                    download_root=str(_model_dir()),
                )
    return _MODEL


def probe_duration(path) -> float | None:
    """Return media duration in seconds if ffprobe works; otherwise None."""
    for exe in FFPROBE_CANDIDATES:
        try:
            res = subprocess.run(
                [exe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
                capture_output=True, text=True, timeout=20,
            )
            if res.returncode == 0:
                val = float(res.stdout.strip().splitlines()[0])
                if math.isfinite(val) and val > 0:
                    return val
        except Exception:
            continue
    return None


def merge_segments(segments, target_sec=13.0, max_sec=19.0, max_words=52, max_windows=24):
    """Group whisper segments into speech windows that fit a typical LLM read."""
    segs = [s for s in segments if (s.get("text") or "").strip()]
    if not segs:
        return []
    total = max(1.0, segs[-1]["end"] - segs[0]["start"])
    if total / max(target_sec, 1.0) > max_windows:
        target_sec = total / max_windows
        max_sec = max(max_sec, target_sec * 1.35)
    windows, cur = [], None
    for s in segs:
        text = re.sub(r"\s+", " ", s["text"]).strip()
        words = len(text.split())
        if cur is None:
            cur = {"start": float(s["start"]), "end": float(s["end"]), "parts": [text], "words": words}
            continue
        new_end = max(cur["end"], float(s["end"]))
        if (new_end - cur["start"] <= max_sec and cur["words"] + words <= max_words
                and not ((cur["end"] - cur["start"]) >= target_sec and cur["words"] >= 8)):
            cur["parts"].append(text)
            cur["end"] = new_end
            cur["words"] += words
        else:
            windows.append({"start": round(cur["start"], 2), "end": round(cur["end"], 2), "text": " ".join(cur["parts"])})
            cur = {"start": float(s["start"]), "end": float(s["end"]), "parts": [text], "words": words}
    if cur is not None:
        windows.append({"start": round(cur["start"], 2), "end": round(cur["end"], 2), "text": " ".join(cur["parts"])})
    # If there are still too many windows, merge adjacent pairs down to the cap.
    while len(windows) > max_windows:
        nxt = []
        for i in range(0, len(windows), 2):
            if i + 1 >= len(windows):
                nxt.append(windows[i])
            else:
                a, b = windows[i], windows[i + 1]
                nxt.append({"start": a["start"], "end": b["end"], "text": (a["text"] + " " + b["text"]).strip()})
        windows = nxt
    return windows


def _find_exe(candidates):
    for exe in candidates:
        found = shutil.which(exe) if not exe.startswith("/") else (exe if __import__("os").path.exists(exe) else None)
        if found:
            return found
    return None


def decode_to_16k(path):
    """Decode any audio/video file to a mono 16 kHz float32 array with ffmpeg.

    This avoids PyAV API drift between faster-whisper and newer av releases, and
    works for both audio and video containers.
    """
    exe = _find_exe(FFMPEG_CANDIDATES)
    if not exe:
        raise MediaError("ffmpeg was not found on this machine, so uploaded media cannot be decoded.")
    try:
        res = subprocess.run(
            [exe, "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"],
            capture_output=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        raise MediaError("The media took too long to decode. Try a shorter clip.")
    except Exception as exc:
        raise MediaError(f"The media could not be decoded as audio/video: {exc}")
    if res.returncode != 0 or not res.stdout:
        err = (res.stderr or b"").decode("utf-8", "replace").strip().splitlines()
        detail = err[-1] if err else "no audio stream was found"
        raise MediaError(f"The media could not be decoded as audio/video: {detail[:240]}")
    audio = np.frombuffer(res.stdout, dtype=np.float32).astype(np.float32, copy=False)
    if audio.size == 0:
        raise MediaError("The media could not be decoded as audio/video: no audio samples were produced.")
    return audio


def transcribe_media(path):
    """Transcribe a media file with faster-whisper tiny.en and return metadata + windows."""
    duration = probe_duration(path)
    if duration is not None and duration > MAX_DURATION_SEC + 1:
        raise MediaError(f"Clip is {duration:.0f}s long. The current limit is {int(MAX_DURATION_SEC)}s (5 minutes).")
    audio = decode_to_16k(path)
    dur = len(audio) / 16000.0
    if dur > MAX_DURATION_SEC + 1:
        raise MediaError(f"Clip is {dur:.0f}s long. The current limit is {int(MAX_DURATION_SEC)}s (5 minutes).")
    if duration is None:
        duration = dur
    try:
        model = _get_model()
    except Exception as exc:
        raise MediaError(f"The speech model could not load: {exc}")
    try:
        seg_iter, info = model.transcribe(
            audio, beam_size=1, best_of=1, vad_filter=True, condition_on_previous_text=False,
            word_timestamps=False,
        )
        raw = []
        for s in seg_iter:
            text = re.sub(r"\s+", " ", (s.text or "")).strip()
            if text:
                raw.append({"start": float(s.start), "end": float(s.end), "text": text})
    except Exception as exc:
        raise MediaError(f"The speech track could not be transcribed: {exc}")
    dur = float(getattr(info, "duration", 0.0) or duration or (raw[-1]["end"] if raw else 0.0))
    if dur > MAX_DURATION_SEC + 1:
        raise MediaError(f"Clip is {dur:.0f}s long. The current limit is {int(MAX_DURATION_SEC)}s (5 minutes).")
    if not raw:
        raise MediaError("No speech was detected. Halo's media path analyzes the speech track only; silent or music-only clips are not supported.")
    windows = merge_segments(raw)
    transcript = " ".join(w["text"] for w in windows)
    return {"duration_sec": round(dur, 2), "segments": windows, "transcript": transcript}
