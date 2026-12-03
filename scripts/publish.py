"""Build the research library from the meeting folders.

  python scripts/publish.py

For every meeting in meetings/ that has a transcript, writes
transcripts/<YYYY-MM-DD> <Meeting type>.md with each timestamp linked to that
moment in the YouTube video, then rebuilds the meeting table in README.md.
YouTube links come from config/youtube-playlist.tsv (id, title, seconds).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEETINGS = ROOT / "meetings"
OUT = ROOT / "transcripts"
PLAYLIST = ROOT / "config" / "youtube-playlist.tsv"
README = ROOT / "README.md"
START, END = "<!-- meetings:start -->", "<!-- meetings:end -->"

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
DATE_RE = re.compile(r"(" + "|".join(MONTHS) + r") (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})")
TS_RE = re.compile(r"^\*\*\[(\d\d):(\d\d):(\d\d)\] ", re.M)


def meeting_type(title):
    t = title.replace("Old Bridge Township", "").strip()
    t = DATE_RE.sub("", t).strip(" ,-")
    t = t.replace("Re-Organization", "Reorganization").replace("Council Reorganization", "Reorganization")
    return re.sub(r"\s+", " ", t) or "Council Meeting"


def is_public(name):
    return "(public comment)" in name or name.lower().startswith("public speaker")


def main():
    videos = {}
    if PLAYLIST.exists():
        for line in PLAYLIST.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                videos[parts[1].strip()] = parts[0].strip()

    OUT.mkdir(exist_ok=True)
    rows, written = [], set()
    for folder in sorted(MEETINGS.iterdir()):
        src = folder / f"{folder.name} - Transcript.md"
        if not src.exists():
            continue
        title = folder.name
        d = DATE_RE.search(title)
        if not d:
            print(f"skipped (no date in title): {title}")
            continue
        date = f"{d.group(3)}-{MONTHS[d.group(1)]:02d}-{int(d.group(2)):02d}"
        kind = meeting_type(title)
        vid = videos.get(title)
        url = f"https://www.youtube.com/watch?v={vid}" if vid else None

        text = src.read_text(encoding="utf-8")
        words = sum(len(t.split()) for t in re.findall(r"^\*\*\[.*?:\*\* (.*)$", text, re.M))
        if vid:
            text = TS_RE.sub(lambda m: (
                f"**[{m.group(1)}:{m.group(2)}:{m.group(3)}]"
                f"(https://youtu.be/{vid}?t={int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))}) "), text)
        text = re.sub(r"Source: `[^`]*`\.", f"Video: [YouTube]({url})." if url else "Video: not linked.", text, count=1)
        text = text.replace("timestamps match the video.", "click any timestamp to open the video at that moment." if url else "timestamps match the video.")

        speakers = re.findall(r"^\*\*\[[^\]]+\](?:\([^)]*\))? (.+?):\*\* ", text, re.M)
        unnamed = sorted({s for s in speakers if re.fullmatch(r"Speaker \d+", s)})
        public = sorted({s for s in speakers if is_public(s)})
        last = re.findall(r"^\*\*\[(\d\d:\d\d):\d\d\]", text, re.M)
        length = f"{int(last[-1][:2])} h {last[-1][3:]} min" if last else ""

        status = "Draft: speaker names to review" if unnamed else "Speakers named"
        text = text.replace("**Transcript with speakers.**", f"**Transcript with speakers.** Status: {status}.", 1)
        name = f"{date} {kind}.md"
        (OUT / name).write_text(text, encoding="utf-8")
        written.add(name)
        rows.append((date, kind, name, length, words, len(public), status, url))

    for stale in OUT.glob("*.md"):
        if stale.name not in written:
            stale.unlink()

    rows.sort(reverse=True)
    table = ["| Date | Meeting | Length | Words | Public speakers | Status | Video |",
             "|---|---|---|---|---|---|---|"]
    for date, kind, name, length, words, npub, status, url in rows:
        link = "transcripts/" + name.replace(" ", "%20")
        table.append(f"| {date} | [{kind}]({link}) | {length} | {words:,} | {npub} | {status} | "
                     + (f"[YouTube]({url})" if url else "") + " |")
    block = f"{START}\n{len(rows)} meetings.\n\n" + "\n".join(table) + f"\n{END}"

    readme = README.read_text(encoding="utf-8")
    readme = re.sub(re.escape(START) + r"[\s\S]*?" + re.escape(END), block, readme)
    README.write_text(readme, encoding="utf-8")
    print(f"published {len(rows)} meetings to transcripts/ and README.md")


if __name__ == "__main__":
    main()
