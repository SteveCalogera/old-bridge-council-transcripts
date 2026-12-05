"""Official township records (minutes, agendas, Summaries of Action, ordinances) as searchable text.

  python scripts/records.py add MANIFEST.tsv     download + convert the documents listed, then rebuild the indexes
  python scripts/records.py index                rebuild the vote table and every board's index
  python scripts/records.py plan FROM_YEAR OUT.tsv [--all]
                                                 write a manifest of every meeting document in
                                                 config/records-inventory.csv from FROM_YEAR on that
                                                 isn't in the library yet, most important first
                                                 (minutes, Summaries of Action, agendas; --all adds
                                                 nothing yet: ordinances and resolutions need their own layout)

MANIFEST.tsv: one document per line, tab-separated: board key, date (YYYY-MM-DD), title, url.
The title is "<Meeting type> - <Document>", the meeting type as in the transcript's file name, so
the meeting's records sort side by side:
  council  2026-01-27  Council Meeting - Minutes  https://files-backend.assets.thrillshare.com/...pdf

For each document:
  - the PDF is kept on this Mac in pdfs/<board folder>/<year>/ (not published: the township hosts it);
  - its text goes to boards/<board folder>/<year>/<date> <title>.md, with a link to the township's
    PDF and to each page of it (scripts/publish.py adds the link to the meeting's video transcript);
  - pages with no text layer (scans) are read with the Mac's text recognition (bin/ocr_pdf) and the
    file says so, because names and numbers read that way can be wrong.
config/records-catalog.csv lists every document (board, date, title, url, pages, how the text was read).
config/records-inventory.csv lists every document found on oldbridge.com (the to-do list).
"""
import csv
import datetime
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "boards"
PDF = ROOT / "pdfs"
CATALOG = ROOT / "config" / "records-catalog.csv"
OCR = ROOT / "bin" / "ocr_pdf"
BOARDS = {k: v for k, v in json.loads((ROOT / "config" / "boards.json").read_text(encoding="utf-8")).items()
          if not k.startswith("_")}
FIELDS = ["board", "date", "title", "url", "file", "pages", "text_pages", "ocr_pages", "retrieved"]
MIN_TEXT = 50          # a page with fewer characters than this is treated as a scan


def folder(board):
    return BOARDS[board]["folder"] if board in BOARDS else board


def load_catalog():
    if not CATALOG.exists():
        return {}
    with CATALOG.open(encoding="utf-8", newline="") as f:
        return {r["url"]: r for r in csv.DictReader(f)}


def save_catalog(cat):
    rows = sorted(cat.values(), key=lambda r: (r["board"], r["date"], r["title"]))
    tmp = CATALOG.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(CATALOG)


def download(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Old Bridge public records library)"})
    for wait in (0, 30, 120):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if not data.startswith(b"%PDF"):
                raise ValueError("not a PDF")
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(dest)
            return
        except Exception as e:  # network hiccup: retry
            err = e
    raise RuntimeError(f"download failed: {url}: {err}")


def ocr_pages(pdf):
    out = subprocess.run([str(OCR), str(pdf)], capture_output=True, text=True, check=True).stdout
    pages = {}
    parts = re.split(r"^=== Page (\d+) ===\n", out, flags=re.M)
    for i in range(1, len(parts), 2):
        pages[int(parts[i])] = parts[i + 1].strip()
    return pages


def read_pdf(pdf):
    """Text of each page, and which pages needed text recognition."""
    doc = pymupdf.open(pdf)
    texts = [p.get_text().strip() for p in doc]
    scanned = [i for i, t in enumerate(texts) if len(t) < MIN_TEXT]
    if scanned:
        ocr = ocr_pages(pdf)
        for i in scanned:
            texts[i] = ocr.get(i + 1, "")
    return texts, [i + 1 for i in scanned]


def clean(t):
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def write_md(row, texts, ocr):
    board, date, title, url = row["board"], row["date"], row["title"], row["url"]
    out = LIB / folder(board) / date[:4] / f"{date} {title}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    bname = BOARDS.get(board, {}).get("name", board.replace("-", " ").title())
    kind, doc = title.rsplit(" - ", 1)
    lines = [f"# {bname}: {doc}, {kind} of {date}", ""]
    lines.append(f"- **Official document:** [PDF on oldbridge.com]({url}) ({len(texts)} pages)")
    if ocr:
        n = "all" if len(ocr) == len(texts) else f"{len(ocr)} of {len(texts)}"
        lines.append(f"- **Text:** {n} pages are scans, read by the Mac's text recognition. "
                     "Names, numbers and votes read this way can be wrong: check the page in the PDF before relying on them.")
    else:
        lines.append("- **Text:** copied from the PDF's own text layer.")
    lines.append("- This is the township's record, converted to text unchanged. Each page heading links to that page of the PDF.")
    lines.append("")
    for i, t in enumerate(texts, 1):
        tag = " (text recognition)" if i in ocr else ""
        lines += [f"## [Page {i}]({url}#page={i}){tag}", "", clean(t) or "*(blank page)*", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def cmd_add(manifest):
    cat = load_catalog()
    rows = [l.split("\t") for l in Path(manifest).read_text(encoding="utf-8").splitlines() if l.strip()]
    for n, (board, date, title, url) in enumerate(rows, 1):
        url = url.strip()
        if " - " not in title:
            print(f"[{n}/{len(rows)}] SKIPPED {date} {title}: title must be '<Meeting type> - <Document>'", flush=True)
            continue
        pdf = PDF / folder(board) / date[:4] / f"{date} {title}.pdf"
        try:
            download(url, pdf)
            texts, ocr = read_pdf(pdf)
        except Exception as e:
            print(f"[{n}/{len(rows)}] FAILED {date} {title}: {e}", flush=True)
            continue
        row = {"board": board, "date": date, "title": title, "url": url}
        out = write_md(row, texts, ocr)
        row.update(file=str(out.relative_to(ROOT)), pages=len(texts), text_pages=len(texts) - len(ocr),
                   ocr_pages=len(ocr), retrieved=datetime.date.today().isoformat())
        cat[url] = row
        save_catalog(cat)
        print(f"[{n}/{len(rows)}] {date} {title}: {len(texts)} pages, {len(ocr)} by text recognition", flush=True)
    cmd_index()


def cmd_index():
    """Rebuild the Council vote table, then every board's index (scripts/publish.py)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import publish
    import votes
    votes.main()
    publish.main()


INVENTORY = ROOT / "config" / "records-inventory.csv"
BOARD_KEYS = {"Council": "council", "Planning Board": "planning-board", "Zoning Board of Adjustment": "zoning-board",
              "Library Board": "library-board"}
MEETING = {"council": "Council Meeting", "planning-board": "Planning Board Meeting",
           "zoning-board": "Zoning Board Meeting"}
MONTH = {m[:3].lower(): i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
# document type from the township's folder name (or the file name); order = priority
DOC_TYPES = [("Executive Session Minutes", r"executive"), ("Minutes", r"minutes"),
             ("Summary of Action", r"summary"), ("Agenda", r"agenda")]
SKIP_NAME = r"cancel|calendar|schedule|notice|\brfp\b|published|\bbid\b|ordinance|resolution"


def board_key(name):
    return BOARD_KEYS.get(name, re.sub(r"[^a-z]+", "-", name.lower()).strip("-"))


def doc_date(name, year):
    """The meeting date in a township file name, in any of the ways they write it."""
    n = re.sub(r"\.(pdf|docx?)$", "", name, flags=re.I)
    cands = []
    for m in re.finditer(r"(20\d\d)[-_. ]+(\d{1,2})[-_. ]+(\d{1,2})(?!\d)", n):
        cands.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    for m in re.finditer(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[ _-]*(\d{1,2})(?:st|nd|rd|th)?\b(?:[ ,_-]+(20\d\d))?", n, re.I):
        cands.append((int(m.group(3) or year), MONTH[m.group(1).lower()], int(m.group(2))))
    for m in re.finditer(r"(?<!\d)(\d{1,2})[-_., ]+(\d{1,2})[-_., ]+(\d{4}|\d{2})(?!\d)", n):
        y = int(m.group(3))
        cands.append((y + 2000 if y < 100 else y, int(m.group(1)), int(m.group(2))))
    for y, mo, d in cands:
        if abs(y - year) <= 1 and 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y}-{mo:02d}-{d:02d}"
    return None


def meeting_kind(board, name):
    base = MEETING.get(board, board.replace("-", " ").title() + " Meeting")
    low = name.lower()
    if "reorg" in low:
        return "Reorganization Meeting" if board == "council" else base.replace(" Meeting", " Reorganization Meeting")
    if "budget" in low and board == "council":
        return "Budget Subcommittee"
    if "workshop" in low:
        return base.replace(" Meeting", " Workshop")
    if "special" in low:
        return "Special " + base
    return base


def cmd_plan(from_year, out):
    norm = lambda u: u.split("?")[0]
    cat = {norm(u) for u in load_catalog()}
    today = datetime.date.today().isoformat()
    with INVENTORY.open(encoding="utf-8", newline="") as f:
        inv = list(csv.DictReader(f))
    plan, unread, seen = [], [], {}
    for r in inv:
        m = re.search(r"\b(20\d\d)\b", r["folder_path"])
        year = int(m.group(1)) if m else 0
        if year < from_year or norm(r["url"]) in cat:
            continue
        if r["type"].lower() != "pdf":
            unread.append((r, "not a PDF"))
            continue
        where = r["folder_path"].split(" / ")[-1] + " " + r["name"]
        if re.search(SKIP_NAME, where, re.I):
            continue
        doc = next((d for d, pat in DOC_TYPES if re.search(pat, where, re.I)), None)
        if not doc:
            continue          # ordinances, resolutions, bill lists, budgets: later, with their own layout
        board = board_key(r["board"])
        date = doc_date(r["name"], year)
        if not date:
            unread.append((r, "no date in the name"))
            continue
        if date > today and doc != "Agenda":    # an agenda can be for an upcoming meeting
            unread.append((r, f"its name gives a future date, {date}"))
            continue
        title = f"{meeting_kind(board, r['name'])} - {doc}"
        k = (board, date, title)
        if k in seen and not re.search(r"revis|amend|updat", r["name"], re.I):
            continue          # same document twice: keep the revised one
        seen[k] = len(plan)
        plan.append((DOC_TYPES.index(next(d for d in DOC_TYPES if d[0] == doc)), board, date, title, r["url"]))
    # one entry per document, revised copies replacing the first
    plan = [p for i, p in enumerate(plan) if seen[(p[1], p[2], p[3])] == i]
    core = ("council", "planning-board", "zoning-board")
    plan.sort(key=lambda p: (p[1] not in core, p[0] == 3, p[0], p[1], p[2]))
    Path(out).write_text("".join(f"{b}\t{d}\t{t}\t{u}\n" for _, b, d, t, u in plan), encoding="utf-8")
    print(f"{len(plan)} documents planned -> {out}")
    for r, why in unread:
        print(f"  not planned ({why}): {r['board']} | {r['folder_path']} | {r['name']}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "add" and len(sys.argv) == 3:
        cmd_add(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "index":
        cmd_index()
    elif len(sys.argv) >= 4 and sys.argv[1] == "plan":
        cmd_plan(int(sys.argv[2]), sys.argv[3])
    else:
        print(__doc__)
        sys.exit(2)
