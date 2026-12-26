"""Compute checksums, row counts and a readable manifest for data/."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_lines(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def main():
    files = []
    for p in sorted(DATA.rglob("*")):
        if not p.is_file() or p.name in ("README.md", "MANIFEST.json"):
            continue
        rel = p.relative_to(ROOT).as_posix()
        files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)})

    go_files = ["data/train.tsv", "data/dev.tsv", "data/test.tsv"]
    sem = sorted((DATA / "semeval2018").glob("*-train.txt"))
    sem_stats = []
    for train in sem:
        prefix = train.name[: -len("-train.txt")]
        stats = {"task": prefix}
        for split in ("train", "dev", "test-gold"):
            f = DATA / "semeval2018" / f"{prefix}-{split}.txt"
            rows = 0
            official = 0
            with open(f, encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh):
                    if i == 0 or not line.strip():
                        continue
                    rows += 1
                    # Official English rows use 2017 IDs in train/dev and 2018 IDs in test-gold.
                    if re.match(r"^(2017|2018)-En-\d+$", line.split("\t")[0].strip()):
                        official += 1
            stats[split] = {"rows": rows, "official_ids": official}
        sem_stats.append(stats)

    manifest = {
        "description": "Local copies of the public datasets used by Halo, with checksums for verification.",
        "computed": "2026-12-26",
        "files": files,
        "goemotions": {p.split("/")[-1]: count_lines(ROOT / p) for p in go_files},
        "semeval2018": sem_stats,
    }
    (DATA / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Halo data manifest", "",
        "All files here are local evidence copies of public research datasets. `MANIFEST.json` has full SHA-256 checksums and row counts.",
        "",
        "## Datasets", "",
        "| Dataset | Files | Rows | Upstream | License / terms |",
        "|---|---|---|---|---|",
        f"| GoEmotions (Demszky et al., 2020), agreement-filtered | `train.tsv`, `dev.tsv`, `test.tsv`, `emotions.txt`, mappings | {manifest['goemotions']['train.tsv']:,} / {manifest['goemotions']['dev.tsv']:,} / {manifest['goemotions']['test.tsv']:,} train/dev/test | https://github.com/google-research/google-research/tree/master/goemotions | Apache 2.0 per the GoEmotions model card (some mirrors list CC BY 4.0 for data) |",
        "| SemEval-2018 Task 1: Affect in Tweets (English) | `semeval2018/*` — EI-reg and V-reg | see table below | https://competitions.codalab.org/competitions/17751 | Free for research; NRC terms ask users to cite the papers and not redistribute. Treat the local copies as research-use-only and check the task terms before republishing. |",
        "| crowd-enVENT (Troiano, Oberländer & Klinger, 2023) | `crowd-enVent/crowd-enVent2023.zip`, extracted `corpus/crowd-enVent_generation.tsv` (6,600 events), `corpus/crowd-enVent_validation.tsv` (6,000 validations) | 4,320 train / 540 val / 540 test after removing validation text IDs and applying the paper's split | https://www.romanklinger.de/data-sets/crowd-enVent2023.zip | CC BY 4.0 for the data (`crowd-enVent/LICENSE.txt`) |",
        "",
        "### Counts and splits", "",
        "- **GoEmotions:** official agreement-filtered split, 28 labels (27 emotions + neutral). Each comment is multi-label; `neutral` is mutually exclusive with the emotions in the source data.",
        "- **SemEval-2018:** test-gold files contain official test rows mixed with extra IDs. Halo keeps only IDs matching `^2018-En-\\d+$` for evaluation. Row counts are in the table below and in `MANIFEST.json`.",
        "- **crowd-enVENT:** Halo removes validation text IDs, then uses an 80/10/10 split with seed 3141592654, reproducing `scripts/create_splits.py` from the dataset repo. Model input is `hidden_emo_text` (emotion words masked).",
        "",
        "| SemEval task | train rows (official IDs) | dev rows (official IDs) | test-gold rows (official IDs) |",
        "|---|---:|---:|---:|",
    ]
    for s in sem_stats:
        lines.append(
            f"| {s['task']} | {s['train']['rows']} ({s['train']['official_ids']}) | "
            f"{s['dev']['rows']} ({s['dev']['official_ids']}) | {s['test-gold']['rows']} ({s['test-gold']['official_ids']}) |"
        )
    lines += [
        "", "## External model checkpoints (not datasets, not stored in `data/`)", "",
        "- `sentence-transformers/all-MiniLM-L6-v2` — frozen sentence encoder for MiniLM head, auxiliary heads, and runtime embeddings. Apache 2.0. Local copy: `models/minilm/`.",
        "- `SamLowe/roberta-base-go_emotions` — open pretrained GoEmotions classifier used as the third ensemble component. MIT. Local copy: `models/roberta_goemotions/`. Trained by its author on GoEmotions; Halo did not train it.",
        "- `faster-whisper` `tiny.en` (CTranslate2 conversion of OpenAI Whisper tiny.en) — speech transcription for uploaded media. faster-whisper is MIT; Whisper weights are MIT. Local copy: `models/whisper/`.",
        "",
        "## Files", "",
        "| Path | Bytes | SHA-256 (first 16) |", "|---|---:|---|",
    ]
    for f in files:
        lines.append(f"| `{f['path']}` | {f['bytes']:,} | `{f['sha256'][:16]}` |")
    lines += ["", "Full hashes: [`MANIFEST.json`](MANIFEST.json).", ""]
    (DATA / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("files", len(files), "go", manifest["goemotions"])
    for s in sem_stats:
        print(s["task"], {k: s[k]["official_ids"] for k in ("train", "dev", "test-gold")})


if __name__ == "__main__":
    main()
