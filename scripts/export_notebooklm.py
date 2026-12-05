"""Combine the library into a few big files for Google NotebookLM.

  python scripts/export_notebooklm.py

NotebookLM allows 50 sources per notebook (500,000 words each), so the transcripts are joined
into one file per board per year, oldest meeting first, in exports/notebooklm/. Every timestamp
keeps its link to that moment of the YouTube video. Also writes
exports/Old Bridge meetings for NotebookLM.zip with all of them, ready to download and upload.
A file that would pass the word limit is split into parts.

  python scripts/export_notebooklm.py --minutes

does the same for the township's official records instead: every board's minutes, executive
session minutes and Summaries of Action, one file per board (split by year when too big; boards
with few records share one file), in exports/notebooklm-minutes/ and
exports/Old Bridge minutes for NotebookLM.zip. Page headings link to the township's PDF.
"""
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "boards"
OUT = ROOT / "exports" / "notebooklm"
ZIP = ROOT / "exports" / "Old Bridge meetings for NotebookLM.zip"
MAX_WORDS = 450_000          # NotebookLM's limit is 500,000 words per source; keep a margin


def main():
    boards = {v["folder"]: v["name"] for k, v in
              json.loads((ROOT / "config" / "boards.json").read_text(encoding="utf-8")).items()
              if not k.startswith("_")}
    groups = defaultdict(list)
    for f in sorted(LIB.glob("*/20??/20* - Transcript.md")):
        groups[(f.parent.parent.name, f.name[:4])].append(f)

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.md"):
        old.unlink()
    made = []
    for (folder, year), files in sorted(groups.items()):
        name = f"Old Bridge {boards.get(folder, folder)} {year}"
        intro = (f"# {name}: meeting transcripts\n\n"
                 f"{len(files)} meetings of the Old Bridge Township (New Jersey) {boards.get(folder, folder)} "
                 f"in {year}, oldest first. Each meeting starts with a level-1 heading giving its date. "
                 "Each paragraph starts with a timestamp and the speaker's name; the timestamp links to that "
                 "moment in the meeting's YouTube video. Transcripts were made by speech recognition, so "
                 "names and numbers can be misheard: check important quotes against the video.\n\n")
        parts, cur, words = [], [], 0
        for f in files:
            text = f.read_text(encoding="utf-8").strip()
            n = len(text.split())
            if cur and words + n > MAX_WORDS:
                parts.append(cur)
                cur, words = [], 0
            cur.append(text)
            words += n
        parts.append(cur)
        for i, part in enumerate(parts, 1):
            fname = name + (f" part {i}" if len(parts) > 1 else "") + ".md"
            body = intro + "\n\n---\n\n".join(part) + "\n"
            (OUT / fname).write_text(body, encoding="utf-8")
            made.append((fname, len(part), len(body.split())))

    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for fname, _, _ in made:
            z.write(OUT / fname, fname)
    for fname, n, w in made:
        print(f"{fname}: {n} meetings, {w:,} words")
    print(f"zip: {ZIP.relative_to(ROOT)} ({ZIP.stat().st_size / 1e6:.1f} MB)")


RECORD_DOCS = ("Minutes", "Executive Session Minutes", "Summary of Action")
SMALL_BOARD = 60_000          # boards with fewer words than this share one "other boards" file


def minutes():
    out = ROOT / "exports" / "notebooklm-minutes"
    zpath = ROOT / "exports" / "Old Bridge minutes for NotebookLM.zip"
    names = {v["folder"]: v["name"] for k, v in
             json.loads((ROOT / "config" / "boards.json").read_text(encoding="utf-8")).items()
             if not k.startswith("_")}
    docs = defaultdict(list)
    for f in sorted(LIB.glob("*/20??/20*.md")):
        if any(f.name.endswith(f" - {d}.md") for d in RECORD_DOCS):
            docs[f.parent.parent.name].append(f)
    name_of = lambda folder: names.get(folder, folder.replace("-", " ").title())
    words = {b: sum(len(f.read_text(encoding="utf-8").split()) for f in fs) for b, fs in docs.items()}
    order = ["council", "planning-board", "zoning-board"]
    big = [b for b in sorted(docs, key=lambda b: (order.index(b) if b in order else 9, b)) if words[b] >= SMALL_BOARD]
    small = sorted(b for b in docs if words[b] < SMALL_BOARD)
    groups = [(f"Old Bridge {name_of(b)} official records", [b]) for b in big]
    if small:
        groups.append(("Old Bridge other boards official records", small))

    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.md"):
        old.unlink()
    made = []
    for title, boards in groups:
        files = sorted((f for b in boards for f in docs[b]), key=lambda f: (f.name[:10], f.parent.parent.name, f.name))
        board_names = ", ".join(name_of(b) for b in boards)
        total = sum(words[b] for b in boards)
        k = -(-total // int(MAX_WORDS * 0.9))    # leave room: documents are big, cuts are rough
        target = total / k                           # aim for k even parts, never past the limit
        parts, cur, n_words = [], [], 0
        for f in files:
            text = f.read_text(encoding="utf-8").strip()
            n = len(text.split())
            if cur and (n_words + n > MAX_WORDS or (len(parts) < k - 1 and n_words + n / 2 > target)):
                parts.append(cur)
                cur, n_words = [], 0
            cur.append((f, text))
            n_words += n
        parts.append(cur)
        for part in parts:
            y0, y1 = part[0][0].name[:4], part[-1][0].name[:4]
            years = y0 if y0 == y1 else f"{y0}-{y1}"
            fname = f"{title} {years}.md"
            intro = (f"# {title}, {years}\n\n"
                     f"The official records of the Old Bridge Township (New Jersey) {board_names}, {years}, oldest first: "
                     f"{len(part)} documents (minutes, executive session minutes and Summaries of Action), as published "
                     "on oldbridge.com and converted to text. Each document starts with a level-1 heading naming the "
                     "board, the document and the meeting date. Each page starts with a heading that links to that page "
                     "of the township's PDF. Most pages were scans read by text recognition, so names and numbers can be "
                     "misread: check anything important against the PDF page. These documents, not the meeting videos, "
                     "are the official record of motions and votes.\n\n")
            body = intro + "\n\n---\n\n".join(t for _, t in part) + "\n"
            (out / fname).write_text(body, encoding="utf-8")
            made.append((fname, len(part), len(body.split())))

    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fname, _, _ in made:
            z.write(out / fname, fname)
    for fname, n, w in made:
        print(f"{fname}: {n} documents, {w:,} words")
    print(f"zip: {zpath.relative_to(ROOT)} ({zpath.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    minutes() if "--minutes" in sys.argv[1:] else main()
