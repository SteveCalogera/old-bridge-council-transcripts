"""Build the research library from the meeting folders and the township's records.

  python scripts/publish.py            publish every meeting whose speakers are all named
  python scripts/publish.py --drafts   also publish meetings that still have "Speaker N" labels

The library is boards/<board folder>/, one folder per board, a subfolder per year, and every
record of a meeting side by side, named "<YYYY-MM-DD> <Meeting type> - <Document>.md":
  - "... - Transcript.md": written here from meetings/<title>/, each timestamp linked to that
    moment in the YouTube video;
  - "... - Minutes.md", "... - Agenda.md", "... - Summary of Action.md": the township's documents
    as text, added by scripts/records.py.
Then rebuilds:
  - boards/<board folder>/README.md   every meeting, with links to each record that exists for it
  - boards/<board folder>/applications.md   Planning/Zoning: every application number heard
  - README.md   the overview of all boards (between the meetings:start/end markers)
and links each meeting's transcript and official documents to each other.
The board comes from the meeting's work/meta.json ("board"), else from its title (config/boards.json).
YouTube links come from config/youtube-playlist.tsv (id, title, seconds).
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEETINGS = ROOT / "meetings"
LIB = ROOT / "boards"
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
        if boards[key].get("title_match") and re.search(boards[key]["title_match"], title, re.I):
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




DOC_RE = re.compile(r"^(\d{4}-\d\d-\d\d) (.+) - ([A-Z][A-Za-z ]+)\.md$")
DOC_ORDER = ["Transcript", "Minutes", "Agenda", "Summary of Action"]
TR_LINE_RE = re.compile(r"^- \*\*Video transcript of this meeting:\*\*.*\n", re.M)
OFFICIAL_RE = re.compile(r"\n\n\*\*Official (?:minutes|records) of this meeting:\*\*[^\n]*", re.M)


def url(path):
    return str(path).replace(" ", "%20")


def documents(board_dir):
    """{(date, meeting type): {document: path}} for every record in a board's folder."""
    docs = defaultdict(dict)
    for f in board_dir.glob("20??/20*.md"):
        m = DOC_RE.match(f.name)
        if m:
            docs[(m.group(1), m.group(2))][m.group(3)] = f
    # The township sometimes labels one meeting two ways ("Special Council Meeting" on the agenda,
    # "Council Meeting" on the minutes). Merge such pairs on the same date into one meeting, keeping
    # the transcript's label (else the more specific one). Different meetings (e.g. a Budget
    # Subcommittee the same day) and pairs that both have the same document stay apart.
    plain = lambda k: re.sub(r"\b(Special|Reorganization|Re-Organization)\b\s*", "", k).strip()
    for date in sorted({d for d, _ in docs}):
        kinds = [k for d, k in docs if d == date]
        for a in kinds:
            for b in kinds:
                if a == b or (date, a) not in docs or (date, b) not in docs or plain(b) == b:
                    continue
                if not (plain(b) == a or (plain(b) == "Meeting" and plain(a) == a)):
                    continue  # b is "Special X" / "X Reorganization ..."; a must be plain "X"
                da, db = docs[(date, a)], docs[(date, b)]
                if set(da) & set(db):
                    continue
                keep, drop = (a, b) if "Transcript" in da else (b, a)
                docs[(date, keep)].update(docs.pop((date, drop)))
    return docs


def same_meeting(docs, date, kind):
    """The documents of one meeting: same date and type, or the only meeting of that date."""
    if (date, kind) in docs:
        return docs[(date, kind)]
    on_day = [k for k in docs if k[0] == date]
    return docs[on_day[0]] if len(on_day) == 1 else {}


def doc_order(name):
    return (DOC_ORDER.index(name) if name in DOC_ORDER else len(DOC_ORDER), name)


def board_list():
    boards = {k: v for k, v in json.loads(BOARDS.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    for d in sorted(LIB.iterdir()) if LIB.exists() else []:   # boards with records but no videos yet
        if d.is_dir() and d.name not in {b["folder"] for b in boards.values()}:
            boards[d.name] = {"folder": d.name, "name": d.name.replace("-", " ").title(), "extras": []}
    return boards


def main():
    drafts = "--drafts" in sys.argv[1:]
    boards = board_list()
    videos = {}
    if PLAYLIST.exists():
        for line in PLAYLIST.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                videos[parts[1].strip()] = parts[0].strip()

    LIB.mkdir(exist_ok=True)
    info = defaultdict(dict)                       # board key -> (date, type) -> transcript facts
    apps = defaultdict(lambda: defaultdict(list))  # board key -> app -> [(date, kind, file, hits)]
    written, held = set(), []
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
        yt = f"https://www.youtube.com/watch?v={vid}" if vid else None

        text = src.read_text(encoding="utf-8")
        speakers = re.findall(r"^\*\*\[[^\]]+\](?:\([^)]*\))? (.+?):\*\* ", text, re.M)
        unnamed = sorted({s for s in speakers if re.fullmatch(r"Speaker \d+", s)})
        if unnamed and not drafts:
            held.append(title)
            continue
        words = sum(len(t.split()) for t in re.findall(r"^\*\*\[.*?:\*\* (.*)$", text, re.M))
        if vid:
            text = TS_RE.sub(lambda m: (
                f"**[{m.group(1)}:{m.group(2)}:{m.group(3)}]"
                f"(https://youtu.be/{vid}?t={int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))}) "), text)
        text = re.sub(r"Source: `[^`]*`\.", f"Video: [YouTube]({yt})." if yt else "Video: not linked.", text, count=1)
        text = text.replace("timestamps match the video.", "click any timestamp to open the video at that moment." if yt else "timestamps match the video.")
        public = sorted({s for s in speakers if is_public(s)})
        last = re.findall(r"^\*\*\[(\d\d:\d\d):\d\d\]", text, re.M)
        length = f"{int(last[-1][:2])} h {last[-1][3:]} min" if last else ""
        status = "Draft: speaker names to review" if unnamed else "Speakers named"
        text = text.replace("**Transcript with speakers.**",
                            f"**{board['name']}.** **Transcript with speakers.** Status: {status}.", 1)

        out_dir = LIB / board["folder"] / date[:4]
        out_dir.mkdir(parents=True, exist_ok=True)
        name = f"{date} {kind} - Transcript.md"
        official = {doc: f for doc, f in same_meeting(documents(LIB / board["folder"]), date, kind).items()
                    if doc != "Transcript"}
        if official:
            links = " · ".join(f"[{doc}]({url(f.relative_to(out_dir) if f.parent == out_dir else Path('..') / f.parent.name / f.name)})"
                               for doc, f in sorted(official.items(), key=lambda kv: doc_order(kv[0])))
            text = re.sub(r"^(\*\*" + re.escape(board["name"]) + r"\.\*\* .*)$",
                          lambda m: m.group(1) + f"\n\n**Official records of this meeting:** {links}. "
                          "The township's documents are the official record of motions and votes.",
                          text, count=1, flags=re.M)
        write_if_changed(out_dir / name, text)
        written.add(out_dir / name)
        info[key][(date, kind)] = dict(length=length, words=words, public=len(public), status=status, video=yt)

        if "applications" in board.get("extras", []):
            for app, hits in find_applications(text, board.get("application_suffix", "")).items():
                apps[key][app].append((date, kind, f"{date[:4]}/{name}", hits))

    # remove transcripts of meetings that no longer exist (or are held back as drafts)
    for stale in LIB.glob("*/20??/* - Transcript.md"):
        if stale not in written:
            stale.unlink()

    overview = ["| Board | Meetings | From | To | Transcripts | Minutes | Other records | |",
                "|---|---|---|---|---|---|---|---|"]
    total = 0
    for key, board in boards.items():
        folder = board["folder"]
        bdir = LIB / folder
        if not bdir.exists():
            continue
        docs = documents(bdir)
        if not docs:
            continue
        # point each official document at the meeting's transcript
        for (date, kind), ds in docs.items():
            tr = same_meeting({k: v for k, v in docs.items() if "Transcript" in v}, date, kind).get("Transcript")
            for doc, f in ds.items():
                if doc == "Transcript":
                    continue
                t = f.read_text(encoding="utf-8")
                new = TR_LINE_RE.sub("", t)
                if tr:
                    line = f"- **Video transcript of this meeting:** [{tr.stem}]({url(tr.name if tr.parent == f.parent else Path('..') / tr.parent.name / tr.name)})\n"
                    new = re.sub(r"^(- \*\*Official document:\*\*.*\n)", lambda m: m.group(1) + line, new, count=1, flags=re.M)
                write_if_changed(f, new)

        meetings = sorted(docs, reverse=True)
        n_tr = sum(1 for k in meetings if "Transcript" in docs[k])
        n_min = sum(1 for k in meetings if "Minutes" in docs[k])
        n_other = sum(len([d for d in docs[k] if d not in ("Transcript", "Minutes")]) for k in meetings)
        total += len(meetings)
        table = [f"# {board['name']}", "",
                 f"{len(meetings)} meetings, {meetings[-1][0]} to {meetings[0][0]}: "
                 f"{n_tr} with a video transcript, {n_min} with official minutes.", "",
                 "- **Transcript:** what was said, made from the meeting video. Every timestamp opens the video at that moment. "
                 "A research draft: check quotes against the video.",
                 "- **Minutes, agendas and other records:** the township's own documents, converted to text. "
                 "They are the official record. Scanned pages were read by text recognition, so check names and numbers "
                 "against the linked PDF page.",
                 "- A blank cell means that record isn't in the library: no video was posted, or the township hasn't "
                 "published the document (yet).", ""]
        see = []
        if (bdir / "votes.md").exists():
            see.append("[every recorded vote](votes.md)")
        if "applications" in board.get("extras", []):
            see.append("[application index](applications.md), every application number mentioned in the transcripts and where")
        if see:
            table += ["See also: " + "; ".join(see) + ".", ""]
        table += ["| Date | Meeting | Transcript | Official records | Length | Public speakers | Video |",
                  "|---|---|---|---|---|---|---|"]
        for date, kind in meetings:
            ds = docs[(date, kind)]
            fi = info[key].get((date, kind), {})
            trc = ""
            if "Transcript" in ds:
                trc = f"[Transcript]({url(Path(date[:4]) / ds['Transcript'].name)})"
                if fi.get("status", "").startswith("Draft"):
                    trc += " (draft)"
            recs = " · ".join(f"[{doc}]({url(Path(date[:4]) / f.name)})"
                              for doc, f in sorted(ds.items(), key=lambda kv: doc_order(kv[0])) if doc != "Transcript")
            table.append(f"| {date} | {kind} | {trc} | {recs} | {fi.get('length', '')} | "
                         f"{fi.get('public', '')} | " + (f"[YouTube]({fi['video']})" if fi.get("video") else "") + " |")
        write_if_changed(bdir / "README.md", "\n".join(table) + "\n")
        overview.append(f"| **{board['name']}** | {len(meetings)} | {meetings[-1][0]} | {meetings[0][0]} | {n_tr} | {n_min} | "
                        f"{n_other} | [Open](boards/{folder}/README.md)"
                        + (" · [Votes](boards/council/votes.md)" if (bdir / "votes.md").exists() else "")
                        + (f" · [Applications](boards/{folder}/applications.md)" if key in apps else "") + " |")

        if "applications" in board.get("extras", []) and key in apps:
            lines = [f"# {board['name']}: application index", "",
                     "Built automatically: every application number the transcripts mention, newest first, "
                     "with the meeting and moment it came up. Numbers can be misheard and some mentions are "
                     "missed, so search the transcripts for the applicant's name and address too. "
                     "Official outcomes are in the board's Summaries of Action, resolutions and minutes.", ""]
            def app_sort(a):
                n, y = a[:-1].split("-")
                return (int(y), int(n))
            for app in sorted(apps[key], key=app_sort, reverse=True):
                ms = sorted(apps[key][app], reverse=True)
                lines.append(f"## #{app}")
                lines.append(f"Mentioned at {len(ms)} meeting{'s' * (len(ms) != 1)}.")
                lines.append("")
                for date, kind, rel, hits in ms:
                    ts, link, speaker, snippet = hits[0]
                    when = f"[{ts}]({link})" if link else ts
                    more = f" (+{len(hits) - 1} more mention{'s' * (len(hits) > 2)})" if len(hits) > 1 else ""
                    lines.append(f"- **{date}** [{kind}]({url(rel)}) at {when}{more}, "
                                 f"{speaker}: \"…{snippet}…\"")
                lines.append("")
            write_if_changed(bdir / "applications.md", "\n".join(lines))

    nb = len(overview) - 2
    block = f"{START}\n{total} meetings across {nb} board{'s' * (nb != 1)}.\n\n" + "\n".join(overview) + f"\n{END}"
    readme = README.read_text(encoding="utf-8")
    readme = re.sub(re.escape(START) + r"[\s\S]*?" + re.escape(END), lambda _: block, readme)
    write_if_changed(README, readme)
    print(f"published {len(written)} transcripts; {total} meetings in the library")
    if held:
        print(f"held back (speakers not all named; use --drafts to publish anyway): {len(held)}")
        for t in held:
            print(f"  {t}")


if __name__ == "__main__":
    main()
