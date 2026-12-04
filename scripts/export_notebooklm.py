"""Combine the library into a few big files for Google NotebookLM.

  python scripts/export_notebooklm.py

NotebookLM allows 50 sources per notebook (500,000 words each), so the transcripts are joined
into one file per board per year, oldest meeting first, in exports/notebooklm/. Every timestamp
keeps its link to that moment of the YouTube video. Also writes
exports/Old Bridge meetings for NotebookLM.zip with all of them, ready to download and upload.
A file that would pass the word limit is split into parts.
"""
import json
import re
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


if __name__ == "__main__":
    main()
