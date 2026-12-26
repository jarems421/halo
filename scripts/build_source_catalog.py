"""Build research/sources.json and research/SOURCES.md from the research notes."""

from __future__ import annotations

import json
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [
    ("research_notes.md", "Research and evidence notes"),
    ("philosophy_emotions_notes.md", "Philosophy of emotion notes"),
    ("philosophy_morality_notes.md", "Moral philosophy and moral psychology notes"),
    ("philosophy_hypotheses.md", "Pre-training hypotheses"),
]


def clean_label(s):
    s = re.sub(r"[*_`]", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ,;:")
    return s or "Source"


def extract(path):
    text = path.read_text(encoding="utf-8")
    found = []
    seen = set()
    # Markdown links first, in order of appearance.
    for m in re.finditer(r"\[([^\[\]]{2,200})\]\((https?://[^)\s]+)\)", text):
        label, url = clean_label(m.group(1)), m.group(2).rstrip(".,;:")
        if url not in seen:
            seen.add(url)
            found.append((label, url))
    # Bare URLs not already captured.
    for m in re.finditer(r"(?<!\()(https?://[^\s\)\]\"<>]+)", text):
        url = m.group(1).rstrip(".,;:")
        if url not in seen:
            seen.add(url)
            found.append((url.split("/")[2], url))
    return found


def main():
    merged = OrderedDict()
    per_doc = OrderedDict()
    for fname, title in DOCS:
        path = ROOT / "docs" / fname
        if not path.exists():
            continue
        items = extract(path)
        per_doc[fname] = {"title": title, "count": len(items), "urls": [u for _, u in items]}
        for label, url in items:
            if url not in merged:
                merged[url] = {"url": url, "labels": [], "cited_in": []}
            entry = merged[url]
            if label not in entry["labels"] and label != url:
                entry["labels"].append(label)
            if fname not in entry["cited_in"]:
                entry["cited_in"].append(fname)
    sources = []
    for url, e in merged.items():
        label = e["labels"][0] if e["labels"] else url.split("/")[2]
        sources.append({"label": label, "url": url, "labels": e["labels"], "cited_in": e["cited_in"]})
    out = ROOT / "research" / "sources.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "description": "Every URL cited in Halo's research and philosophy notes, deduplicated.",
        "compiled": "2026-12-26",
        "unique_sources": len(sources),
        "by_document": per_doc,
        "sources": sources,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Halo source catalog", "",
        "Generated from the notes in `docs/`. Machine-readable copy: [`sources.json`](sources.json).", "",
        "| Document | Unique sources |", "|---|---:|",
    ]
    for fname, meta in per_doc.items():
        lines.append(f"| [`{fname}`](../docs/{fname}) | {meta['count']} |")
    lines += ["", f"**Total unique sources: {len(sources)}**", ""]
    # Group by document, listing sources cited there.
    for fname, meta in per_doc.items():
        lines += [f"## {meta['title']} (`{fname}`)", ""]
        for i, s in enumerate(sources, 1):
            if fname in s["cited_in"]:
                label = s["labels"][0] if s["labels"] else s["url"]
                lines.append(f"{i}. [{clean_label(label)}]({s['url']})")
        lines.append("")
    (ROOT / "research" / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"unique sources: {len(sources)}")
    for fname, meta in per_doc.items():
        print(f"  {fname}: {meta['count']}")


if __name__ == "__main__":
    main()
