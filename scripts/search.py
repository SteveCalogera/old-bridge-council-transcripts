"""Search every meeting transcript (or every official record), with spelling variants, and show where each hit is.

  python scripts/search.py TERM [TERM ...] [options]

TERMs are phrases, matched case-insensitively (a hit on any one counts). Every TERM that appears
in config/aliases.md is widened to all its listed spellings automatically.

Options:
  --board B       only this board (council, planning-board, zoning-board, ...); repeatable
  --from D        meetings on or after D (2025, 2025-03, 2025-03-15)
  --to D          meetings on or before D
  --speaker S     only paragraphs whose speaker label contains S (use a surname: "Razzoli")
  --all T         also require phrase T in the same paragraph; repeatable (e.g. TERM=warehouse --all vote)
  --regex         treat TERMs as regular expressions
  --exact         do not add spelling variants
  --around N      also print N paragraphs before and after each hit (who asked, who answered)
  --full          print whole paragraphs instead of a snippet around the match
  --counts        only a table of hits per meeting
  --max N         print at most N hits per meeting (default 20; the count is always complete)
  --records       search the township's official records (minutes, agendas, Summaries of Action)
                  instead of the transcripts; each hit links to the page of the township's PDF.
                  A "paragraph" is then a whole page, so --all means "on the same page".

To check a quote before reporting it, search for its exact words with --exact: a quote that is
not found is not in the transcripts.

Output: hits grouped by meeting, oldest first, each with its clickable timestamp, speaker and
text, then a coverage summary: what was searched and how many meetings had hits.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "boards"
PAGE_RE = re.compile(r"^## \[Page (\d+)\]\(([^)]*)\)")
ALIASES = ROOT / "config" / "aliases.md"
PARA_RE = re.compile(r"^\*\*\[(\d\d:\d\d:\d\d)\](?:\(([^)]*)\))? (.+?):\*\* (.*)$")


def date_bound(s, end):
    if not s:
        return None
    parts = s.split("-")
    pad = ("12", "31") if end else ("01", "01")
    while len(parts) < 3:
        parts.append(pad[len(parts) - 1])
    return "-".join(parts)


def alias_groups():
    groups = []
    if ALIASES.exists():
        for line in ALIASES.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 2 or set(cells[0]) <= set("-: ") or cells[0] == "Correct":
                continue
            main = re.sub(r"\s*\(.*?\)", "", cells[0]).strip()
            variants = [main] + [v.strip() for v in cells[1].split(",") if v.strip()]
            groups.append(variants)
    return groups


def expand(terms, exact):
    """Add every spelling listed in config/aliases.md for a term (or for a surname in it)."""
    out = list(terms)
    if exact:
        return out
    for group in alias_groups():
        names = {v.lower() for v in group} | {w.lower() for w in group[0].split() if len(w) > 3}
        if any(t.lower() in names for t in terms):
            out += [v for v in group if v.lower() not in {o.lower() for o in out}]
    return out


def snippet(text, m, width=160):
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("…" if a else "") + text[a:m.start()] + "**" + m.group(0) + "**" + text[m.end():b] + ("…" if b < len(text) else "")


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("terms", nargs="*")
    ap.add_argument("--board", action="append")
    ap.add_argument("--from", dest="lo")
    ap.add_argument("--to", dest="hi")
    ap.add_argument("--speaker")
    ap.add_argument("--all", action="append", default=[])
    ap.add_argument("--regex", action="store_true")
    ap.add_argument("--exact", action="store_true")
    ap.add_argument("--around", type=int, default=0)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--counts", action="store_true")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("--records", action="store_true")
    ap.add_argument("-h", "--help", action="store_true")
    a = ap.parse_args()
    if a.help or not (a.terms or a.speaker):
        sys.exit(__doc__)

    terms = expand(a.terms, a.exact or a.regex)
    pats = [t if a.regex else r"(?<!\w)" + re.escape(t).replace(r"\ ", r"[\s-]+") + r"(?!\w)" for t in terms]
    pat = re.compile("|".join(pats), re.I) if pats else None
    musts = [re.compile(re.escape(t), re.I) for t in a.all]
    lo, hi = date_bound(a.lo, False), date_bound(a.hi, True)

    pattern = "*/20??/20*.md" if a.records else "*/20??/20* - Transcript.md"
    files = sorted((f for f in LIB.glob(pattern)
                    if (not a.board or f.parent.parent.name in a.board)
                    and (not a.records or not f.name.endswith(" - Transcript.md"))),
                   key=lambda f: (f.name[:10], f.parent.parent.name, f.name))
    files = [f for f in files if (not lo or f.name[:10] >= lo) and (not hi or f.name[:10] <= hi)]
    if not files:
        sys.exit("No meetings match those boards and dates.")

    total, hit_meetings, rows = 0, 0, []
    for f in files:
        paras = []
        raw = f.read_text(encoding="utf-8")
        draft = "Status: Draft" in raw[:2000]
        if a.records:                       # one "paragraph" per page of the document
            doc = f.stem.rsplit(" - ", 1)[-1]
            page = None
            for line in raw.splitlines():
                m = PAGE_RE.match(line)
                if m:
                    page = [f"p.{m.group(1)}", m.group(2), doc, ""]
                    paras.append(page)
                elif page is not None and line.strip():
                    page[3] += (" " if page[3] else "") + line.strip()
            paras = [tuple(p) for p in paras]
        else:
            for line in raw.splitlines():
                m = PARA_RE.match(line)
                if m:
                    paras.append(m.groups())
        hits = []
        for i, (ts, link, spk, text) in enumerate(paras):
            if a.speaker and a.speaker.lower() not in spk.lower():
                continue
            m = pat.search(text) if pat else True
            if not m or not all(r.search(text) for r in musts):
                continue
            hits.append((i, m))
        if not hits:
            continue
        hit_meetings += 1
        total += len(hits)
        board = f.parent.parent.name
        name = f.stem if a.records else f.stem[:-len(" - Transcript")]
        rows.append((name, board, len(hits), draft))
        if a.counts:
            continue
        print(f"\n## {name} ({board}): {len(hits)} hit{'s' * (len(hits) != 1)}"
              + (" [DRAFT: speaker names not reviewed]" if draft else ""))
        print(f"File: {f.relative_to(ROOT)}")
        shown = set()
        for i, m in hits[:a.max]:
            for j in range(max(0, i - a.around), min(len(paras), i + a.around + 1)):
                if j in shown:
                    continue
                shown.add(j)
                ts, link, spk, text = paras[j]
                body = text if (a.full or j != i or m is True) else snippet(text, m)
                if j != i:              # context paragraphs stay short, even with --full
                    body = body[:300] + ("…" if len(body) > 300 else "")
                mark = "" if j == i else "   (context) "
                print(f"- {mark}[{ts}]({link}) **{spk}:** {body}")
            if a.around:
                print()
        if len(hits) > a.max:
            print(f"- … {len(hits) - a.max} more in this meeting (raise --max to see them)")

    if a.counts and rows:
        print("| Meeting | Board | Hits | Speaker names |\n|---|---|---|---|")
        for name, board, n, draft in rows:
            print(f"| {name} | {board} | {n} | {'DRAFT, not reviewed' if draft else 'reviewed'} |")

    boards = sorted({f.parent.parent.name for f in files})
    unit = "official documents" if a.records else "meeting transcripts"
    print("\n---\nCoverage: searched " + ", ".join(boards) + f"; {len(files)} {unit} from "
          f"{files[0].name[:10]} to {files[-1].name[:10]}.")
    known = [v["folder"] for k, v in json.loads((ROOT / "config" / "boards.json").read_text()).items()
             if not k.startswith("_")]
    missing = [b for b in known if b not in boards and (not a.board or b in a.board)]
    if missing:
        print(f"Not searched (no {unit} in the library for these dates): " + ", ".join(missing) + ".")
    print("Terms: " + "; ".join(terms) + (f"; speaker contains '{a.speaker}'" if a.speaker else "")
          + (f"; same paragraph must contain: {', '.join(a.all)}" if a.all else ""))
    print(f"Result: {total} hit{'s' * (total != 1)} in {hit_meetings} of {len(files)} {unit}.")
    if not a.records:
        print("Official records (minutes, agendas, Summaries of Action) were not searched: add --records to search them.")


if __name__ == "__main__":
    main()
