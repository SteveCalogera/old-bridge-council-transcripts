"""Build the research library from the meeting folders.

  python scripts/publish.py

For every meeting in meetings/ that has a transcript, writes
transcripts/<board folder>/<YYYY-MM-DD> <Meeting type>.md with each timestamp linked to that
moment in the YouTube video. Then rebuilds:
  - transcripts/<board folder>/README.md   the board's meeting table
  - transcripts/<board folder>/applications.md   Planning/Zoning: every application number heard
  - README.md   the overview of all boards (between the meetings:start/end markers)
The board comes from the meeting's work/meta.json ("board"), else from its title (config/boards.json).
YouTube links come from config/youtube-playlist.tsv (id, title, seconds).
"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEETINGS = ROOT / "meetings"
OUT = ROOT / "transcripts"
PLAYLIST = ROOT / "config" / "youtube-playlist.tsv"
BOARDS = ROOT / "config" / "boards.json"
README = ROOT / "README.md"
START, END = "<!-- meetings:start -->", "<!-- meetings:end -->"

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
DATE_RE = re.compile(r"(" + "|".join(MONTHS) + r") (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})")
TS_RE = re.compile(r"^\*\*\[(\d\d):(\d\d):(\d\d)\] ", re.M)
PARA_RE = re.compile(r"^\*\*\[(\d\d:\d\d:\d\d)\](?:\(([^)]*)\))? (.+?):\*\* (.*)$", re.M)
# Application numbers as said aloud and transcribed: "#27-2023Z", "27-2023 Z", "number 27 dash 2023".
APP_RE = re.compile(
    r"(?:(?:application|app\.?|number|no\.?|#)\s*(?:number\s*)?#?\s*)?"
    r"\b(\d{1,3})\s*(?:-|–|dash)\s*(20[0-3]\d)\s*-?\s*([PZ]A?)?\b", re.I)
APP_CONTEXT = re.compile(r"application|app\.?|number|no\.?|#", re.I)


def meeting_type(title):
    t = re.sub(r"\s*\([^)]*\)\s*$", "", title)           # "(Enhanced Audio)"
    t = t.replace("Old Bridge Township", "").replace("Old Bridge", "").strip()
    t = DATE_RE.sub("", t).strip(" ,-")
    t = t.replace("Re-Organization", "Reorganization").replace("Council Reorganization", "Reorganization")
    return re.sub(r"\s+", " ", t) or "Meeting"


def is_public(name):
    return "(public comment)" in name or name.lower().startswith("public speaker")


def board_of(folder, title, boards):
    meta = folder / "work" / "meta.json"
    if meta.exists():
        key = json.loads(meta.read_text(encoding="utf-8")).get("board") or ""
        if key in boards:
            return key
    # council last: other boards' titles never say "Council", but check them first anyway
    for key in sorted(boards, key=lambda k: k == "council"):
        if re.search(boards[key]["title_match"], title, re.I):
            return key
    return None


def find_applications(text, suffix):
    """{app number: [(timestamp, link, snippet)]} for one transcript."""
    hits = defaultdict(list)
    for ts, link, speaker, para in PARA_RE.findall(text):
        for m in APP_RE.finditer(para):
            num, year, suf = m.group(1), m.group(2), (m.group(3) or "").upper()
            before = para[max(0, m.start() - 25):m.start() + 1]
            if not suf and not APP_CONTEXT.search(m.group(0) + before):
                continue                              # a bare "5-2024" is probably not an application
            if suf and not suf.startswith(suffix):
                continue                              # the other board's application, mentioned in passing
            key = f"{int(num)}-{year}{suffix}"
            snippet = para[max(0, m.start() - 80):m.end() + 120].strip()
            hits[key].append((ts, link, speaker, snippet))
    return hits


def write_if_changed(path, text):
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def main():
    boards = {k: v for k, v in json.loads(BOARDS.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    videos = {}
    if PLAYLIST.exists():
        for line in PLAYLIST.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                videos[parts[1].strip()] = parts[0].strip()

    OUT.mkdir(exist_ok=True)
    rows = defaultdict(list)                  # board key -> meeting rows
    apps = defaultdict(lambda: defaultdict(list))  # board key -> app -> [(date, kind, file, hits)]
    written = set()
    for folder in sorted(MEETINGS.iterdir()):
        src = folder / f"{folder.name} - Transcript.md"
        if not src.exists():
            continue
        title = folder.name
        d = DATE_RE.search(title)
        if not d:
            print(f"skipped (no date in title): {title}")
            continue
        key = board_of(folder, title, boards)
        if not key:
            print(f"skipped (no board matches): {title}")
            continue
        board = boards[key]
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
        text = text.replace("**Transcript with speakers.**",
                            f"**{board['name']}.** **Transcript with speakers.** Status: {status}.", 1)
        out_dir = OUT / board["folder"]
        out_dir.mkdir(exist_ok=True)
        name = f"{date} {kind}.md"
        write_if_changed(out_dir / name, text)
        written.add(out_dir / name)
        rows[key].append((date, kind, name, length, words, len(public), status, url))

        if "applications" in board.get("extras", []):
            for app, hits in find_applications(text, board.get("application_suffix", "")).items():
                apps[key][app].append((date, kind, name, hits))

    # remove transcripts of meetings that no longer exist (and the old flat layout)
    for stale in OUT.rglob("*.md"):
        if stale not in written and stale.name not in ("README.md", "applications.md"):
            stale.unlink()

    overview = ["| Board | Meetings | From | To | Speakers named | |", "|---|---|---|---|---|---|"]
    for key in sorted(rows, key=lambda k: list(boards).index(k)):
        board, rs = boards[key], sorted(rows[key], reverse=True)
        folder = board["folder"]
        table = [f"# {board['name']}: meeting transcripts", "",
                 f"{len(rs)} meetings, {rs[-1][0]} to {rs[0][0]}. "
                 "Click a meeting for its transcript; every timestamp in it opens the video at that moment.", ""]
        if "applications" in board.get("extras", []):
            table += ["See also: [application index](applications.md), every application number mentioned and where.", ""]
        table += ["| Date | Meeting | Length | Words | Public speakers | Status | Video |",
                  "|---|---|---|---|---|---|---|"]
        for date, kind, name, length, words, npub, status, url in rs:
            table.append(f"| {date} | [{kind}]({name.replace(' ', '%20')}) | {length} | {words:,} | {npub} | {status} | "
                         + (f"[YouTube]({url})" if url else "") + " |")
        write_if_changed(OUT / folder / "README.md", "\n".join(table) + "\n")
        named = sum(1 for r in rs if r[6] == "Speakers named")
        overview.append(f"| **{board['name']}** | {len(rs)} | {rs[-1][0]} | {rs[0][0]} | {named} of {len(rs)} | "
                        f"[Meetings](transcripts/{folder}/README.md)"
                        + (f" · [Applications](transcripts/{folder}/applications.md)" if key in apps else "") + " |")

        if "applications" in board.get("extras", []):
            lines = [f"# {board['name']}: application index", "",
                     "Built automatically: every application number the transcripts mention, newest first, "
                     "with the meeting and moment it came up. Numbers can be misheard and some mentions are "
                     "missed, so search the transcripts for the applicant's name and address too. "
                     "Official outcomes are in the board's resolutions and minutes on oldbridge.com.", ""]
            def app_sort(a):
                n, y = a[:-1].split("-")
                return (int(y), int(n))
            for app in sorted(apps.get(key, {}), key=app_sort, reverse=True):
                meetings = sorted(apps[key][app], reverse=True)
                lines.append(f"## #{app}")
                lines.append(f"Mentioned at {len(meetings)} meeting{'s' * (len(meetings) != 1)}.")
                lines.append("")
                for date, kind, name, hits in meetings:
                    ts, link, speaker, snippet = hits[0]
                    when = f"[{ts}]({link})" if link else ts
                    more = f" (+{len(hits) - 1} more mention{'s' * (len(hits) > 2)})" if len(hits) > 1 else ""
                    lines.append(f"- **{date}** [{kind}]({name.replace(' ', '%20')}) at {when}{more}, "
                                 f"{speaker}: \"…{snippet}…\"")
                lines.append("")
            write_if_changed(OUT / folder / "applications.md", "\n".join(lines))

    total = sum(len(v) for v in rows.values())
    plural = "s" * (len(rows) != 1)
    block = f"{START}\n{total} meetings across {len(rows)} board{plural}.\n\n" + "\n".join(overview) + f"\n{END}"
    readme = README.read_text(encoding="utf-8")
    readme = re.sub(re.escape(START) + r"[\s\S]*?" + re.escape(END), lambda _: block, readme)
    write_if_changed(README, readme)
    print(f"published {total} meetings ({', '.join(f'{boards[k]['name']}: {len(v)}' for k, v in rows.items())})")


if __name__ == "__main__":
    main()
