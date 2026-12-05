"""Pull every recorded vote out of the Council minutes in boards/council/.

  python scripts/votes.py            writes boards/council/votes.csv and boards/council/votes.md

The minutes follow one pattern: "On a motion by X, seconded by Y, ..." then a roll call
("Ayes: ... Nays: ... Abstentions: ... Absent from Dias: ...") then the text of the resolution(s)
or ordinance(s) it decided. A consent-agenda roll call covers every resolution printed after it,
until the next motion. Each row links to the page of the minutes it came from.

This is machine extraction from (often scanned) minutes: every row says which page to check.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC = ROOT / "boards" / "council"
PAGE_RE = re.compile(r"^## \[Page (\d+)\]\(([^)]*)\)", re.M)
ITEM_RE = re.compile(r"^\s*(?:TOWNSHIP OF OLD BRIDGE\s+)?(RESOLUTION|ORDINANCE)\s+(?:(?:NO\.?|NUMBER|#)\s*)?([0-9]{1,4}\s*-\s*[0-9]{1,4}[A-Z]?)", re.I | re.M)
MOTION_RE = re.compile(r"(?:On a motion (?:made )?by|Moved by) (.{1,80}?),? seconded by (.{1,80}?)(?:,|\.| with | and |$)", re.I | re.S)
TALLY = [("ayes", r"Ayes?"), ("nays", r"Nays?"), ("abstain", r"Abstentions?|Abstain(?:ed)?"),
         ("absent", r"Absent(?: from (?:the )?Dais| from Dias)?")]
TALLY_RE = re.compile(r"^\s*(" + "|".join(p for _, p in TALLY) + r")\s*[:;]\s*(.*)$", re.I | re.M)
# Council members since 2020 and the spellings scans and typos produce. Add new members as they
# join; a name not listed here is not counted.
MEMBERS = {
    "Accettulli": r"Acc?ett?ull?i", "DePalma": r"De\s?Palma", "Desai": r"Desa[il]", "Merwin": r"Merwin",
    "Paskitti": r"Pask[il]tt?i?", "Razzoli": r"Razz?oll?i?", "Von Stetten": r"(?:Von\s*)?S[tl]ett?[eo]n",
    "Greenberg-Belli": r"Gre?en?berg", "Sohor": r"Soh[oa]r", "DeCaro": r"De\s?[CG]aro",
    "Garcia": r"Garcia", "Murphy": r"M(?:urphy|uphy|urhy)",
    "Walker": r"Walker", "Brown": r"Brown", "Cahill": r"Cahill",   # 2020-2023 council
}
TITLES = r"(?:Council\s*(?:Persons?|men|man|woman|members?)|Council\s+(?:Vice\s+)?President|Dr\.|Mayor|Mr\.|Mrs\.|Ms\.)"


def surnames(text, roster=None):
    """Council members named in a tally line (tolerates scan slips like 'Razzolli', 'Sletten')."""
    return [name for name, pat in MEMBERS.items() if re.search(r"\b" + pat, text, re.I)]



def title_after(text, pos):
    """The measure's title: capital-letter lines after its number, up to WHEREAS / BE IT / blank."""
    lines = text[pos:pos + 600].split("\n")[1:]
    out = []
    for l in lines:
        s = l.strip()
        if not s or re.match(r"(WHEREAS|BE IT|NOW,? THEREFORE|SECTION)", s, re.I) or s.startswith("## "):
            break
        out.append(s)
        if len(" ".join(out)) > 300:
            break
    return re.sub(r"\s+", " ", " ".join(out)).strip(" .")


def parse(md):
    text = md.read_text(encoding="utf-8")
    pages = [(m.start(), int(m.group(1)), m.group(2)) for m in PAGE_RE.finditer(text)]
    page_at = lambda pos: max((p for p in pages if p[0] <= pos), default=(0, 1, ""))
    m = re.search(r"answering present(.{0,500}?)(?:\n[A-Z][A-Z /&]{6,}\n|\n\n)", text, re.S | re.I)
    present = surnames(re.split(r"Absent|arrived", m.group(1), flags=re.I)[0]) if m else []
    date = md.name[:10]
    events = []  # (pos, kind, data)
    for m in MOTION_RE.finditer(text):
        events.append((m.start(), "motion", (re.sub(r"\s+", " ", m.group(1)), re.sub(r"\s+", " ", m.group(2)))))
    for m in TALLY_RE.finditer(text):
        kind = next(k for k, p in TALLY if re.fullmatch(p, m.group(1), re.I))
        # a tally can wrap onto the next line(s): take continuation lines that don't start a new tally
        rest = text[m.end():m.end() + 300].split("\n")[1:]
        val = m.group(2)
        for l in rest:
            s = l.strip()
            if (not s or TALLY_RE.match(l) or re.match(r"\s*(TOWNSHIP|RESOLUTION|ORDINANCE|On a motion|##)", l, re.I)
                    or (s.isupper() and len(s) > 3) or re.search(r"\b(the|of|that|noted|was|were|is|for|to)\b", s)):
                break  # a heading or a sentence: the roll call has ended
            val += " " + l.strip()
        events.append((m.start(), kind, val))
    for m in ITEM_RE.finditer(text):
        events.append((m.start(), "item", (m.group(1).title(), re.sub(r"\s", "", m.group(2)), m.end())))
    events.sort(key=lambda e: e[0])

    # Two layouts: from 2021 the motion and roll call come first and the measures it decided follow;
    # in 2020 each measure is printed first and its own "Moved by ..." roll call follows it.
    vote_after = len(re.findall(r"Moved by", text, re.I)) > len(re.findall(r"On a motion", text, re.I))
    rows, motion, vote, pending = [], None, None, []

    def record(item, vote):
        typ, num, end = item
        if any(r["number"] == num and r["type"] == typ for r in rows):
            return  # the same measure named twice (e.g. in a later reference)
        p = vote["page"]
        rows.append({
            "date": date, "type": typ, "number": num, "title": title_after(text, end),
            "motion_by": (vote["motion"] or ("", ""))[0], "seconded_by": (vote["motion"] or ("", ""))[1],
            "ayes": "; ".join(vote["ayes"]), "nays": "; ".join(vote["nays"]),
            "abstain": "; ".join(vote["abstain"]), "absent": "; ".join(vote["absent"]),
            "result": ("passed" if len(vote["ayes"]) > len(vote["nays"]) else "failed")
                      + ("" if not present or len(set(vote["ayes"] + vote["nays"] + vote["abstain"] + vote["absent"])) >= len(present)
                         else "; check: fewer names than members present"),
            "minutes": f"{md.parent.name}/{md.name}", "page": p[1], "pdf_page": p[2],
        })

    def close():  # vote-after layout: a finished roll call decides the measures printed before it
        nonlocal vote, pending
        if vote is not None:
            for item in pending:
                record(item, vote)
            pending = []
        vote = None

    for pos, kind, data in events:
        if kind == "motion":
            if vote_after:
                close()
            motion, vote = data, None
        elif kind in ("ayes", "nays", "abstain", "absent"):
            if vote is None or kind == "ayes":
                if vote_after:
                    close()
                vote = {"ayes": [], "nays": [], "abstain": [], "absent": [], "motion": motion, "page": page_at(pos)}
            vote[kind] = surnames(data)
        elif kind == "item":
            if vote_after:
                close()
                pending.append(data)
            elif vote is not None:
                record(data, vote)
            # else: a measure printed without a recorded vote (e.g. first-reading title list)
    if vote_after:
        close()
    return rows


def main():
    rows, per_meeting = [], []
    for md in sorted(REC.glob("20??/20* - Minutes.md")):
        got = parse(md)
        rows += got
        per_meeting.append((md, len(got)))
    fields = ["date", "type", "number", "title", "motion_by", "seconded_by", "ayes", "nays", "abstain", "absent",
              "result", "minutes", "page", "pdf_page"]
    with (REC / "votes.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    md = ["# Township Council: recorded votes", "",
          f"{len(rows)} resolutions and ordinances with a roll-call vote, taken from the official minutes in this folder.",
          "**Machine-extracted, mostly from scanned pages.** Check the linked page of the minutes before relying on a vote.",
          "Split votes (any nay or abstention) are in bold.", "",
          "| Date | Measure | Title | Nays | Abstained | Absent | Source |", "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["date"], r["number"]), reverse=True):
        split = r["nays"] or r["abstain"]
        meas = f"{r['type']} {r['number']}"
        title = r["title"][:140] + ("…" if len(r["title"]) > 140 else "")
        src = f"[minutes p.{r['page']}]({r['minutes'].replace(' ', '%20')}) · [PDF]({r['pdf_page']})"
        md.append(f"| {r['date']} | {'**' + meas + '**' if split else meas} | {title} | {r['nays']} | {r['abstain']} | {r['absent']} | {src} |")
    none = [(m, n) for m, n in per_meeting if n == 0]
    md += ["", "## Minutes with no votes listed here", "",
           "These minutes are in the library but no roll call could be matched to a resolution or ordinance, "
           "usually because the votes are recorded as check marks in a table (as in parts of 2021), which text "
           "recognition can't read, or because the meeting passed no measures. Open the minutes to see the votes.", ""]
    md += [f"- [{m.name[:-3]}]({m.parent.name}/{m.name.replace(' ', '%20')})" for m, n in reversed(none)]
    (REC / "votes.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(rows)} votes; split votes: {sum(1 for r in rows if r['nays'] or r['abstain'])}")


if __name__ == "__main__":
    main()
