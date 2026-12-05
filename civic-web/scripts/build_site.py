"""Civic web, Sprint 4: build the browsable profile site from what Sprints 1-3 collected.

Run from anywhere (it finds the project folder itself):

    python3 -I private/civic-web/site/build_site.py

Reads (never writes) Sprint 1 (private/civic-web/*.csv, firm-money-join.md, build/firmdefs.py),
Sprint 2 (private/civic-web/money/), Sprint 3 (private/civic-web/land/), and the library's
boards/council/votes.csv, the Planning/Zoning applications.md indexes and the transcripts.
Writes only private/civic-web/site/out/ and site/out-public/ (the public edition: firm and
project pages only, Steve's choice of 4 Dec 2026). Each has: index.html (the browsing page, copied from
site/app.html) and data/*.json (one record per line).

Sprint 5 addition: after the private edition is written, private/civic-web/wider/tools/site_wider.py
adds out/data/wider.json (ELEC statewide, Board of Education, Fire District 4, county items, lawsuits,
and whatever Steve downloads by hand). The public edition never gets it, and app.html only shows those
sections when the file is there, so the public edition looks exactly as before.

Rules built in:
- Every line carries its source link (document page, ELEC record, data.nj.gov record, video timestamp).
- Name-only matches are shown as "may be the same as" / "matched by name", never merged.
- Daniel's Law: no owner names or owner mailing addresses are read at all; for residential lots
  (tax class 2) and for applications by private individuals the street address, sale prices and
  the individual's name are left off; 35-2025Z keeps a blank block and lot.
"""
import csv
import html
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

SITE = Path(__file__).resolve().parent
CW = SITE.parent                      # private/civic-web
ROOT = CW.parent.parent               # project folder
OUT = SITE / "out"
DATA = OUT / "data"
GITHUB = "https://github.com/SteveCalogera/old-bridge-public-meetings/blob/main/"

csv.field_size_limit(10**9)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def esc(s):
    return html.escape(s or "", quote=True)


# ---------------------------------------------------------------- helpers
TITLE_WORDS = {"esq", "mr", "mrs", "ms", "dr", "jr", "sr", "ii", "iii", "the", "of", "and", "esquire"}


def name_tokens(s):
    s = re.sub(r"\(.*?\)", " ", s or "")
    toks = re.findall(r"[a-z]+", s.lower())
    return frozenset(t for t in toks if len(t) > 1 and t not in TITLE_WORDS)


def num_key(n, kind="R"):
    """Join numbers across sources. Ordinances -> 'YYYY-N' ('25-01' -> '2025-1');
    resolutions -> 'YY-N' ('21-060' -> '21-60', '297-2020' -> '20-297')."""
    n = (n or "").strip()
    n = re.sub(r"^(ordinance|resolution|res\.?|ord\.?)\s*#?\s*", "", n, flags=re.I)
    m = re.fullmatch(r"(\d+)-(\d+)", n)
    if not m:
        return n
    a, b = m.group(1), m.group(2)
    if kind == "O":
        if len(a) == 2:
            a = "20" + a
        return f"{int(a)}-{int(b)}"
    if len(b) == 4 and len(a) <= 3:          # 297-2020
        a, b = b[2:], a
    elif len(a) == 4:                         # 2020-10
        a = a[2:]
    return f"{int(a)}-{int(b)}"


def app_key(a):
    a = (a or "").strip().lstrip("#").upper()
    m = re.match(r"0*(\d+)-(\d{4})([A-Z]+)$", a)
    return f"{m.group(1)}-{m.group(2)}{m.group(3)}" if m else a


def lot_hash(pin):
    _, block, lot = pin.split("_", 2)
    return "lot-" + block.replace(".", "-") + "-L" + lot.replace(".", "-").replace("_", "-")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


ORG_RE = re.compile(
    r"\b(llc|l\.l\.c|inc|corp|corporation|co|company|associates|assoc|partners|partnership|lp|llp|"
    r"trust|church|fellowship|township|board|boe|realty|properties|property|development|developers|"
    r"holdings|group|bank|center|centre|school|schools|estates|village|renewal|enterprises|ventures|"
    r"investments|management|wawa|walmart|brixmor|ministries|temple|mosque|congregation|club|"
    r"association|authority|county|hospital|medical|homes|builders|construction|plaza|mall|market|"
    r"marketplace|gc|golf|storage|solar|power|energy|business|apartments|condominium|condo|mua|"
    r"utilities|utility|station|jcp&l|verizon|pseg|t-mobile|cellco|wireless|tower|towers|fuel|"
    r"petroleum|auto|motors|dealership|restaurant|foods|food|plc|pc|p\.c|ltd|nj|realtors|shoprite|"
    r"academy|daycare|learning|kingdom|synagogue|parish|diocese|society|foundation|league|post|"
    r"lodge|fire|district|seniors|senior|housing|preservation|segme|regency|glenwood)\b",
    re.I)


def is_org(applicant):
    a = (applicant or "").strip()
    if not a:
        return False
    if ORG_RE.search(a):
        return True
    return False


def strip_city(ev):
    return re.sub(r";\s*city [^;()]*", "", ev or "")


# ---------------------------------------------------------------- mini markdown (Sprint 1 report sections)
def md_inline(t):
    t = esc(t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"\[([^\]]+)\]\(#(f-[a-z0-9-]+)\)", r'<a href="#firm-\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def md_to_html(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].startswith("|"):
                tbl.append(lines[i])
                i += 1
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl]
            body = [r for r in cells[1:] if not all(re.fullmatch(r":?-+:?", c or "-") for c in r)]
            h = "".join(f"<th>{md_inline(c)}</th>" for c in cells[0])
            b = "".join("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="scroll"><table class="stack"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        if re.match(r"\s*([-*]|\d+\.) ", ln):
            tag = "ol" if re.match(r"\s*\d+\. ", ln) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.) ", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.) ", "", lines[i]))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{md_inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        m = re.match(r"(#{2,6}) (.*)", ln)
        if m:
            out.append(f"<h4>{md_inline(re.sub(r'<a id=.*?</a>', '', m.group(2)))}</h4>")
            i += 1
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("|") and not re.match(r"\s*([-*]|\d+\.) |#", lines[i]):
            para.append(lines[i])
            i += 1
        out.append("<p>" + md_inline(" ".join(para)) + "</p>")
    return "".join(out)


# ---------------------------------------------------------------- load sources
def load_firmdefs():
    ns = {}
    exec(compile((CW / "build" / "firmdefs.py").read_text(), "firmdefs.py", "exec"), ns)
    return ns["FIRMS"]


def main():
    people = rows(CW / "people.csv")
    firms = rows(CW / "firms.csv")
    roles = rows(CW / "roles.csv")
    appts = rows(CW / "appointments.csv")
    gifts = rows(CW / "donations.csv")
    votes = rows(ROOT / "boards/council/votes.csv")
    apps_lot = rows(CW / "land/applications-by-lot.csv")
    redev = rows(CW / "land/redevelopment.csv")
    lots = rows(CW / "land/lots-with-activity.csv")
    lot_hist = rows(CW / "land/lot-history.csv")
    mentions = rows(CW / "land/raw/application-mentions.csv")
    catalog = rows(CW / "money/catalog.csv")
    twp_lines = rows(CW / "money/data/township-bill-vendor-lines.csv")
    rda_lines = rows(CW / "money/data/redevelopment-bill-lines.csv")
    mua_years = rows(CW / "money/data/mua-vendor-years.csv")
    bids = rows(CW / "money/data/bids.csv")
    FIRMS = load_firmdefs()
    lot_pins = {r["pams_pin"] for r in lots}
    # parcels: only the fields we may show, only for lots with activity. Owner columns are never read.
    parcel = {}
    with open(CW / "land/parcels.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["pams_pin"] in lot_pins:
                parcel[r["pams_pin"]] = {k: r[k] for k in ("property_class", "class_description", "building_description",
                                                           "land_description", "year_built", "facility_name")}
    permits = defaultdict(list)
    with open(CW / "land/permits.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["pams_pin"] in lot_pins:
                permits[r["pams_pin"]].append(r)

    gaps = []  # (where, what) found while building; written to site/README via the report

    # ------------------------------------------------ votes
    V = []
    for r in votes:
        V.append({
            "d": r["date"], "t": r["type"][0], "n": r["number"], "ti": r["title"],
            "m": r["motion_by"], "s": r["seconded_by"], "a": r["ayes"], "no": r["nays"],
            "ab": r["abstain"], "x": r["absent"], "r": r["result"], "u": r["pdf_page"],
            "md": r["minutes"], "pg": r["page"],
        })
    votes_by_num = defaultdict(list)
    for i, v in enumerate(V):
        votes_by_num[(v["t"], num_key(v["n"], v["t"]))].append(i)

    # ------------------------------------------------ firm matchers
    firm_by_id = {f["firm_id"]: f for f in firms}
    firm_res = {}
    for fid, (_, _, pats) in FIRMS.items():
        if fid in firm_by_id:
            firm_res[fid] = [re.compile(p, re.I) for p in pats]
    SUFFIX = r"\b(llc|inc|corp|corporation|pc|p c|co|company|llp|lp|ltd|the)\b"

    def core(s):
        s = re.sub(r"[^a-z0-9& ]+", " ", (s or "").lower())
        s = re.sub(SUFFIX, " ", s)
        return re.sub(r"\s+", " ", s).strip()

    firm_core = {}
    for f in firms:
        if f["firm_id"] not in firm_res:
            c = core(f["name"])
            if len(c) >= 6:
                firm_core.setdefault(c, f["firm_id"])

    def match_firms(text, anchored_ok=True):
        hits = set()
        for fid, pats in firm_res.items():
            for p in pats:
                if p.search(text or ""):
                    hits.add(fid)
                    break
        c = core(text)
        if c in firm_core:
            hits.add(firm_core[c])
        return hits

    # ------------------------------------------------ people: spellings, votes surname, gifts
    P = {}
    tok_to_people = defaultdict(set)
    for p in people:
        pid = p["person_id"]
        spells = [s.strip() for s in p["spellings_seen"].split(";") if s.strip()]
        P[pid] = {
            "id": pid, "h": "person-" + slug(pid), "name": p["name"], "sp": sorted(set(spells) | {p["name"]}),
            "firms": [x.strip() for x in p["firm_ids"].split(";") if x.strip()] if p["firm_ids"] else [],
            "may": [], "notes": p["match_notes"], "roles": [], "tags": set(), "given": [], "recv": [],
            "vote": "", "talks": [],
        }
        for s in [p["name"]] + spells:
            t = name_tokens(s)
            if len(t) >= 2:
                tok_to_people[t].add(pid)
        for m in re.finditer(r"(p-[a-z0-9-]+)\s*\(([^)]*)\)", p["possible_same_as"] or ""):
            P[pid]["may"].append({"id": m.group(1), "why": m.group(2)})
    for x in P.values():  # firm_ids may be comma separated
        fl = []
        for f in x["firms"]:
            fl += [y.strip() for y in f.split(",") if y.strip()]
        x["firms"] = [f for f in fl if f in firm_by_id]

    TAGS = [("Council member", r"council member|councilman|councilwoman|council president|council vice|ward \d council|class iii|class a member \(council"),
            ("Mayor", r"\bmayor\b"),
            ("Board or committee member", r"member|chair|commissioner|alternate|vice chair|secretary"),
            ("Township staff", r"township staff|administrator|clerk|officer|director|engineer|inspector|cfo|financial officer"),
            ("Professional", r"attorney|counsel|engineer|planner|auditor|prosecutor|consultant|architect|appraiser|bond")]
    for r in roles:
        if r["entity_type"] != "person" or r["entity_id"] not in P:
            continue
        x = P[r["entity_id"]]
        st = r["source_type"]
        if st == "ELEC itemized contributions":
            x["tags"].add("ELEC donor")
            x["elec_row"] = {"ev": strip_city(r["evidence"]), "u": r["link"]}
            continue
        if st == "ELEC filings (recipient)":
            x["tags"].add("Received campaign money")
            continue
        if st == "Council minutes (roll calls)":
            x["vote"] = r["name_as_written"]
        if st == "meeting transcripts":
            x["tags"].add("Speaks in meeting videos")
        role_l = (r["role"] + " " + r["body"]).lower()
        for tag, pat in TAGS:
            if re.search(pat, role_l):
                x["tags"].add(tag)
                break
        x["roles"].append({
            "role": r["role"], "body": r["body"], "s": r["start"], "e": r["end"], "st": st,
            "doc": r["source_doc"], "pt": r["page_or_time"], "u": r["link"], "ev": strip_city(r["evidence"]),
        })

    # gifts given: by matching the donor name to a person's spellings (token sets)
    recips = Counter(g["recipient"] for g in gifts)
    recip_person = {}
    for rname in recips:
        t = name_tokens(re.sub(r"^mayor\s+", "", rname, flags=re.I))
        if t in tok_to_people and len(tok_to_people[t]) == 1:
            recip_person[rname] = next(iter(tok_to_people[t]))
        else:
            # e.g. "Tony Paskitti" -> Anthony Paskitti: same surname + recipient role
            sur = rname.split()[-1].lower()
            cand = [pid for pid, x in P.items() if "Received campaign money" in x["tags"] and x["name"].lower().endswith(sur)]
            if len(cand) == 1:
                recip_person[rname] = cand[0]
    unmatched_donor_people = 0
    G = []
    for i, g in enumerate(gifts):
        rec = {"d": g["date"], "amt": float(g["amount"] or 0), "donor": g["donor_as_filed"], "kind": g["donor_kind"],
               "emp": g["employer_as_filed"], "to": g["recipient"], "to_p": recip_person.get(g["recipient"], ""),
               "el": g["election"], "f": g["firm_id"], "fb": g["firm_basis"], "u": g["elec_link"], "by": ""}
        t = name_tokens(g["donor_as_filed"])
        if g["donor_kind"] in ("Individual", "Not Provided", "official") and t in tok_to_people:
            ids = tok_to_people[t]
            if len(ids) == 1:
                rec["by"] = next(iter(ids))
        elif g["donor_kind"] == "Individual":
            unmatched_donor_people += 1
        G.append(rec)
        if rec["by"]:
            P[rec["by"]]["given"].append(i)
            P[rec["by"]]["tags"].add("ELEC donor")
        if rec["to_p"]:
            P[rec["to_p"]]["recv"].append(i)
            P[rec["to_p"]]["tags"].add("Received campaign money")

    # ------------------------------------------------ transcripts (for transcript links on projects)
    PARA_RE = re.compile(r"^\*\*\[(\d\d:\d\d:\d\d)\](?:\(([^)]*)\))? (.+?):\*\* (.*)$")
    TR = []  # (board, date, meeting, ts, url, speaker, text)
    for f in sorted((ROOT / "boards").glob("*/*/*Transcript.md")):
        board = f.parent.parent.name
        if board not in ("planning-board", "zoning-board", "council", "redevelopment-agency"):
            continue
        m = re.match(r"(\d{4}-\d\d-\d\d) (.*) - Transcript\.md", f.name)
        if not m:
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            pm = PARA_RE.match(ln)
            if pm and pm.group(2):
                TR.append((board, m.group(1), m.group(2), pm.group(1), pm.group(2), pm.group(3), pm.group(4),
                           str(f.relative_to(ROOT))))
    TR_LOW = [t[6].lower() for t in TR]

    def snippet(text, i, n=110):
        a = max(0, i - n)
        return ("…" if a else "") + text[a:i + n + 20] + ("…" if i + n + 20 < len(text) else "")

    # application number index from applications.md
    IDX = defaultdict(list)
    LINE_RE = re.compile(r'^- \*\*(\d{4}-\d\d-\d\d)\*\* \[([^\]]+)\]\(([^)]*)\) at \[([\d:]+)\]\(([^)]+)\)(?: \(\+(\d+) more mentions?\))?, ([^:]+): "(.*)"\s*$')
    for board in ("planning-board", "zoning-board"):
        cur = None
        for ln in (ROOT / "boards" / board / "applications.md").read_text(encoding="utf-8").splitlines():
            if ln.startswith("## #"):
                cur = app_key(ln[3:].strip())
                continue
            m = LINE_RE.match(ln)
            if m and cur:
                IDX[cur].append({"d": m.group(1), "mt": m.group(2), "ts": m.group(4), "u": m.group(5),
                                 "more": m.group(6) or "", "sp": m.group(7), "q": m.group(8),
                                 "doc": f"boards/{board}/" + m.group(3).replace("%20", " ")})

    # ------------------------------------------------ lots
    LOT = {}
    for r in lots:
        pin = r["pams_pin"]
        pc = parcel.get(pin, {})
        klass = r["property_class"] or pc.get("property_class", "")
        LOT[pin] = {
            "pin": pin, "h": lot_hash(pin), "b": r["block"], "l": r["lot"], "cls": klass,
            "clsd": r["class_description"] or pc.get("class_description", ""),
            "loc": r["property_location"], "on_map": r["on_current_parcel_list"], "on_tax": r["on_2025_tax_list"],
            "nv": r["net_assessed_value"], "nv16": r["net_value_2016"], "nv25": r["net_value_2025"],
            "sales": r["sales_2016_2025"], "chg": r["tax_list_changes_2016_2025"], "ac": r["acres"],
            "zone": r["zoning_on_tax_record"], "pub": r["public_owner_type"], "napps": r["board_applications"],
            "areas": r["redevelopment_areas_named"], "pilot": r["pilot_or_financial_agreement"],
            "pcost": r["permit_construction_cost"], "bdesc": pc.get("building_description", ""),
            "yb": pc.get("year_built", ""), "fac": pc.get("facility_name", ""),
            "apps": [], "redev": [], "permits": [], "votes": [], "hist": [], "find": [], "private": False,
        }
    for pin, ps in permits.items():
        for r in sorted(ps, key=lambda r: r["permit_date"], reverse=True):
            LOT[pin]["permits"].append({
                "d": r["permit_date"], "no": r["permit_no"], "st": r["status"], "ty": r["permit_type"],
                "ug": r["use_group_description"], "cd": r["census_description"], "c": r["construction_cost"],
                "sf": r["square_feet"], "un": (int(r["units_gained_sale"] or 0) + int(r["units_gained_rent"] or 0)),
                "u": f"https://data.nj.gov/resource/w9se-dmra.json?pk={r['record_id']}"})
    for r in lot_hist:
        if r.get("pams_pin") in LOT:
            LOT[r["pams_pin"]]["hist"].append(r)

    # ------------------------------------------------ applications (projects)
    PROJ = {}
    app_rows = defaultdict(list)
    for r in apps_lot:
        app_rows[app_key(r["application"])].append(r)
    ment_by_app = defaultdict(list)
    for m in mentions:
        ment_by_app[app_key(m["app"])].append(m)

    STOP1 = {"entertainment", "holdings", "vision", "overlook", "properties", "property", "realty", "development",
             "developers", "partners", "management", "group", "enterprises", "associates", "investments", "ventures",
             "homes", "builders", "construction", "church", "estates", "village", "center", "plaza", "storage", "solar",
             "power", "energy", "trust", "bank", "real", "estate", "township", "the", "route", "highway", "main"}
    surnames = {x["name"].split()[-1].lower() for x in P.values() if x["name"].split()}

    def tr_term(applicant):
        base = re.sub(r"\b(old bridge|urban renewal|new jersey|nj)\b", " ", applicant, flags=re.I)
        cut = re.split(r"\b(?:llc|l\.l\.c|inc|corp|c/o|d/b/a|t/a)\b|,|\(", base, flags=re.I)[0]
        for cand in (core(cut), core(base)):
            toks = cand.split()
            if not toks or all(t.isdigit() for t in toks):
                continue
            if len(toks) == 1 and (toks[0] in STOP1 or len(toks[0]) < 5 or toks[0] in surnames):
                continue
            if len(toks) >= 2 and all(t in STOP1 or t.isdigit() for t in toks):
                continue
            return cand
        return ""

    for a, rs in app_rows.items():
        r0 = rs[0]
        applicant = r0["applicant"]
        org = is_org(applicant)
        lots_here = []
        for r in rs:
            if a == "35-2025Z":
                continue  # township left it blank; keep it blank
            if r["pams_pin"]:
                lots_here.append({"pin": r["pams_pin"], "b": r["block"], "l": r["lot"], "match": r["parcel_match"],
                                  "src": r["block_lot_page"], "n": r["block_lot_doc_count"]})
        residential = any(LOT.get(x["pin"], {}).get("cls", "") in ("2",) for x in lots_here)
        show_addr = org and not residential and a != "35-2025Z"
        p = {
            "id": a, "h": "app-" + a, "k": "application", "board": r0["board"],
            "app": applicant if org else "", "org": org, "addr": r0["address_as_written"] if show_addr else "",
            "lots": lots_here, "dec": r0["decision"], "decd": r0["decision_date"], "decu": r0["decision_page"],
            "decdoc": r0["decision_doc"], "ls": r0["latest_status"], "lsd": r0["latest_status_date"],
            "fs": r0["first_seen"], "lsn": r0["last_seen"], "note": r0["note"] if org else "",
            "recs": [], "idx": [], "tr": [], "firms": [], "related": [], "find": [],
        }
        for m in sorted(ment_by_app.get(a, []), key=lambda m: m["date"]):
            p["recs"].append({"d": m["date"], "kind": m["kind"], "doc": m["doc"], "u": m["page"],
                              "dec": m["decisions"]})
        for e in IDX.get(a, []):
            if not org:
                e = dict(e, q="")  # the quote can name the private applicant
            p["idx"].append(e)
        if org:
            for fid in match_firms(applicant):
                p["firms"].append(fid)
            c = tr_term(applicant)
            if c:
                pat = re.compile(r"\b" + re.escape(c).replace(r"\ ", r"[\s,.-]+") + r"\b")
                hits = [i for i, t in enumerate(TR_LOW) if pat.search(t)
                        and TR[i][0] in ("planning-board", "zoning-board", "council", "redevelopment-agency")]
                seen_m = Counter()
                for i in hits:
                    key = (TR[i][0], TR[i][1])
                    seen_m[key] += 1
                    if seen_m[key] > 2:
                        continue
                    t = TR[i]
                    mm = pat.search(TR_LOW[i])
                    p["tr"].append({"b": t[0], "d": t[1], "mt": t[2], "ts": t[3], "u": t[4], "sp": t[5],
                                    "q": snippet(t[6], mm.start())})
                p["tr_terms"] = c
                p["tr_meet"] = len(seen_m)
                p["tr"] = sorted(p["tr"], key=lambda x: x["d"])[:40]
        PROJ[p["h"]] = p
        for x in lots_here:
            if x["pin"] in LOT:
                LOT[x["pin"]]["apps"].append(p["h"])
                if not org:
                    LOT[x["pin"]]["private"] = True

    # ------------------------------------------------ redevelopment instruments, ordinances, areas
    inst = defaultdict(list)
    for r in redev:
        inst[r["instrument"]].append(r)
    AREA = defaultdict(lambda: {"inst": set(), "lots": set()})
    for name, rs in inst.items():
        m = re.match(r"(Ordinance|Resolution) (\S+)", name)
        if m:
            kind = "ordinance" if m.group(1) == "Ordinance" else "resolution"
            t = "O" if kind == "ordinance" else "R"
            h = ("ord-" if kind == "ordinance" else "res-") + slug(num_key(m.group(2), t))
            vkey = (t, num_key(m.group(2), t))
        else:
            kind, h, vkey = "plan or study", "doc-" + slug(name), None
        p = PROJ.setdefault(h, {"id": name, "h": h, "k": kind, "title": "", "rows": [], "votes": [], "lots": [],
                                "areas": [], "firms": [], "find": []})
        lotset = []
        for r in rs:
            area = r["area"]
            if area:
                AREA[area]["inst"].add(h)
                if r["pams_pin"]:
                    AREA[area]["lots"].add(r["pams_pin"])
                if area not in p["areas"]:
                    p["areas"].append(area)
            p["rows"].append({"area": area, "act": r["action"], "d": r["date"], "ent": r["entity"], "b": r["block"],
                              "l": r["lot"], "pin": r["pams_pin"], "loc": r["property_location"],
                              "doc": r["source_document"], "u": r["source_page"], "ocr": r["read_by_ocr"],
                              "ctx": r["context"]})
            if r["pams_pin"] and r["pams_pin"] in LOT:
                LOT[r["pams_pin"]]["redev"].append({"h": h, "id": name, "area": area, "act": r["action"], "d": r["date"],
                                                    "u": r["source_page"], "ctx": r["context"]})
        if vkey:
            p["votes"] = votes_by_num.get(vkey, [])
            if not p["votes"]:
                gaps.append(("project", f"{name}: no roll call with this number in boards/council/votes.csv"))
    # every other Council ordinance in votes.csv gets a page too
    for (t, n), idxs in votes_by_num.items():
        if t != "O":
            continue
        h = "ord-" + slug(n)
        if h not in PROJ:
            PROJ[h] = {"id": "Ordinance " + n.replace("-", "-", 1), "h": h, "k": "ordinance", "title": "", "rows": [], "votes": idxs,
                       "lots": [], "areas": [], "firms": [], "find": []}
    # titles, firms and lots named in roll-call titles
    BL_RE = re.compile(r"\bBlock\s+(\d+(?:\.\d+)?)\s*,?\s*Lots?\s+((?:\d+(?:\.\d+)?)(?:\s*(?:,|&|and)\s*\d+(?:\.\d+)?)*)", re.I)
    for i, v in enumerate(V):
        for m in BL_RE.finditer(v["ti"]):
            for lot in re.findall(r"\d+(?:\.\d+)?", m.group(2)):
                pin = f"1215_{m.group(1)}_{lot}"
                if pin in LOT:
                    LOT[pin]["votes"].append(i)
    vote_firms = defaultdict(list)
    for i, v in enumerate(V):
        for fid in match_firms(v["ti"]):
            vote_firms[fid].append(i)
    for p in PROJ.values():
        if p["k"] in ("ordinance", "resolution"):
            if p["votes"]:
                p["title"] = V[p["votes"][-1]]["ti"]
            fs = set()
            for i in p["votes"]:
                fs |= match_firms(V[i]["ti"])
                for m in BL_RE.finditer(V[i]["ti"]):
                    for lot in re.findall(r"\d+(?:\.\d+)?", m.group(2)):
                        pin = f"1215_{m.group(1)}_{lot}"
                        if pin in LOT and pin not in p["lots"]:
                            p["lots"].append(pin)
            for r in p["rows"]:
                if r["pin"] in LOT and r["pin"] not in p["lots"]:
                    p["lots"].append(r["pin"])
                fs |= match_firms(r["ent"]) if r["ent"] else set()
            p["firms"] = sorted(fs)
        elif p["k"] == "plan or study":
            p["lots"] = sorted({r["pin"] for r in p["rows"] if r["pin"] in LOT})
    for area, a in AREA.items():
        h = "area-" + slug(area)
        apps_here = sorted({ap for pin in a["lots"] if pin in LOT for ap in LOT[pin]["apps"]})
        PROJ[h] = {"id": area, "h": h, "k": "redevelopment area", "inst": sorted(a["inst"]),
                   "lots": sorted(x for x in a["lots"] if x in LOT), "lots_off": sorted(x for x in a["lots"] if x not in LOT),
                   "apps": apps_here, "firms": [], "find": []}
    for p in PROJ.values():
        if p["k"] == "application":
            rel = set()
            for x in p["lots"]:
                for rd in LOT.get(x["pin"], {}).get("redev", []):
                    rel.add(rd["h"])
            p["related"] = sorted(rel)

    # ------------------------------------------------ worth-checking and findings from the sprint reports
    land_md = (CW / "land/README.md").read_text(encoding="utf-8")
    sec = land_md.split("## First findings", 1)[1].split("\n## ", 1)[0]
    LOTREF = re.compile(r"Block (\d+(?:\.\d+)?),? [Ll]ots? ((?:\d+(?:\.\d+)?)(?:(?:, | and |–)\d+(?:\.\d+)?)*)")
    for item in re.findall(r"^\d+\. (.*)$", sec, flags=re.M):
        worth = "worth checking" in item.lower()
        html_item = md_inline(item)
        pins = set()
        for m in LOTREF.finditer(item):
            for lot in re.findall(r"\d+(?:\.\d+)?", m.group(2)):
                pins.add(f"1215_{m.group(1)}_{lot}")
        for pin in pins:
            if pin in LOT:
                LOT[pin]["find"].append({"w": worth, "html": html_item, "src": "Sprint 3 report (land), First findings"})
        for an in set(re.findall(r"\b\d+-20\d\dP?A?Z?\b", item)):
            h = "app-" + app_key(an)
            if h in PROJ:
                PROJ[h]["find"].append({"w": worth, "html": html_item, "src": "Sprint 3 report (land), First findings"})
        for on in set(re.findall(r"(?:Ordinance|Ord\.) (20\d\d-\d+)", item)) | set(re.findall(r"\*\*(20\d\d-\d+)", item)):
            h = "ord-" + slug(num_key(on, "O"))
            if h in PROJ:
                PROJ[h]["find"].append({"w": worth, "html": html_item, "src": "Sprint 3 report (land), First findings"})

    join_md = (CW / "firm-money-join.md").read_text(encoding="utf-8")
    FIRMSEC = {}
    for m in re.finditer(r'^### <a id="(f-[a-z0-9-]+)"></a>(.*?)$\n(.*?)(?=^### |^## )', join_md, flags=re.M | re.S):
        FIRMSEC[m.group(1)] = md_to_html(m.group(3))
    worth = join_md.split("## Worth checking", 1)[1].split("\n## ", 1)[0]
    FIRMWORTH = defaultdict(list)
    for item in re.findall(r"^\d+\. (.*)$", worth, flags=re.M):
        head = re.match(r"\*\*(.*?)\*\*", item)
        for fid in match_firms(head.group(1) if head else item[:120]):
            FIRMWORTH[fid].append(md_inline(item))
    summary_row = {}
    for m in re.finditer(r"^\| \[(.*?)\]\(#(f-[a-z0-9-]+)\) \|(.*)$", join_md, flags=re.M):
        summary_row[m.group(2)] = m.group(3)

    # ------------------------------------------------ money matched to firms
    cat_url = {}
    for c in catalog:
        cat_url[(c["date"] + " " + c["title"]).strip()] = c["url"]
        cat_url.setdefault(("mua", c["date"][:4]), None)
    mua_list_url = {}
    for c in catalog:
        if c["source"] == "mua-vendor-lists":
            mua_list_url[c["date"][:4]] = c["url"]
    PAY = defaultdict(lambda: {"twp": [], "rda": [], "mua": [], "bids": [], "names": set()})
    vend_cache = {}
    # vendor-name fixes found while checking the matches (bill lists print names differently)
    VEXTRA = {"f-eri": [r"environmental resolution", r"enironmental resolution"]}
    VEXCLUDE = {"f-remington-vernick": r"law enforcement"}
    VREQUIRE = {"f-volk": r"insurance|group"}   # a payee who only shares the surname is not the firm

    def vmatch(name):
        if name not in vend_cache:
            hits = match_firms(name)
            for fid, pats in VEXTRA.items():
                if any(re.search(p, name, re.I) for p in pats):
                    hits.add(fid)
            hits = {f for f in hits if not (f in VEXCLUDE and re.search(VEXCLUDE[f], name, re.I))
                    and not (f in VREQUIRE and not re.search(VREQUIRE[f], name, re.I))}
            vend_cache[name] = hits
        return vend_cache[name]

    for r in twp_lines:
        for fid in vmatch(r["vendor"]):
            PAY[fid]["twp"].append({"d": r["list"], "v": r["vendor"], "a": float(r["amount"] or 0), "u": r["url"], "pg": r["page"]})
            PAY[fid]["names"].add(r["vendor"])
    missing_rda_url = 0
    for r in rda_lines:
        for fid in vmatch(r["vendor"]):
            u = cat_url.get(r["list"])
            if u:
                u = u + "#page=" + r["page"]
            else:
                missing_rda_url += 1
            PAY[fid]["rda"].append({"d": r["date"], "v": r["vendor"], "a": float(r["amount"] or 0), "u": u or "", "pg": r["page"]})
            PAY[fid]["names"].add(r["vendor"])
    for r in mua_years:
        for fid in vmatch(r["vendor"]):
            yrs = [y.strip() for y in r["fiscal_years_ending_May_31"].split(",") if y.strip()]
            PAY[fid]["mua"].append({"v": r["vendor"], "yrs": [{"y": y, "u": mua_list_url.get(y, "")} for y in yrs]})
    for r in bids:
        if r["awarded_to"]:
            for fid in vmatch(r["awarded_to"]):
                PAY[fid]["bids"].append({"no": r["contract_no"], "ti": r["title"], "d": r["opening_date"][:10],
                                         "st": r["status"], "v": r["awarded_to"], "u": "https://bids.oldbridge.com/SitePages/BidSearch.aspx"})

    # ------------------------------------------------ firms
    FIRM = {}
    for f in firms:
        fid = f["firm_id"]
        FIRM[fid] = {
            "id": fid, "h": "firm-" + slug(fid), "name": f["name"], "kind": f["kind"],
            "sp": [s.strip() for s in f["spellings_seen"].split(";") if s.strip()],
            "roles_sum": f["township_roles (role, body, years, award type)"], "notes": f["notes"],
            "gt": f["gifts_total"], "appts": [], "roles": [], "gifts": [], "people": [], "votes": vote_firms.get(fid, []),
            "pay": {}, "apps": [], "rep": FIRMSEC.get(fid, ""), "worth": FIRMWORTH.get(fid, []),
            "both": fid in summary_row,
        }
    for a in appts:
        if a["firm_id"] in FIRM:
            FIRM[a["firm_id"]]["appts"].append({
                "y": a["year"], "d": a["date"], "body": a["body"], "as": a["firm_as_written"], "per": a["person"],
                "role": a["role"], "aw": a["award_type"], "amt": a["amount_nte"], "cn": a["contract_no"],
                "res": a["resolution_no"], "act": a["action"], "doc": a["source_doc"], "pg": a["page"],
                "u": a["page_link"], "ev": a["evidence"]})
    for r in roles:
        if r["entity_type"] == "firm" and r["entity_id"] in FIRM and r["source_type"] != "minutes (professional appointment)":
            FIRM[r["entity_id"]]["roles"].append({"role": r["role"], "body": r["body"], "s": r["start"], "e": r["end"],
                                                  "st": r["source_type"], "doc": r["source_doc"], "pt": r["page_or_time"],
                                                  "u": r["link"], "ev": strip_city(r["evidence"])})
    for i, g in enumerate(G):
        if g["f"] in FIRM:
            FIRM[g["f"]]["gifts"].append(i)
    for pid, x in P.items():
        for fid in x["firms"]:
            FIRM[fid]["people"].append(pid)
    for fid, pay in PAY.items():
        if fid in FIRM:
            FIRM[fid]["pay"] = {k: (sorted(v, key=lambda r: r.get("d", ""), reverse=True) if k != "names" else sorted(v))
                                for k, v in pay.items()}
    for p in PROJ.values():
        if p["k"] == "application":
            for fid in p["firms"]:
                if fid in FIRM:
                    FIRM[fid]["apps"].append(p["h"])
        elif p["k"] in ("ordinance", "resolution"):
            for fid in p["firms"]:
                if fid in FIRM:
                    FIRM[fid].setdefault("proj", []).append(p["h"])

    # ------------------------------------------------ privacy pass on lots
    for pin, L in LOT.items():
        residential = L["cls"] == "2"
        L["residential"] = residential
        if residential or L["private"]:
            L["loc"] = ""
            L["sales"] = ""
            L["hist"] = []
            L["chg"] = ""
            L["bdesc"] = ""
            L["fac"] = ""
        else:
            L["hist"] = [{"y": h.get("tax_year", ""), "cls": h.get("property_class", ""), "nv": h.get("net_taxable_value", ""),
                          "dd": h.get("deed_date", ""), "pr": h.get("sale_price", ""), "nu": h.get("sale_nonusable_code", ""),
                          "bk": h.get("deed_book", ""), "pg": h.get("deed_page", "")}
                         for h in sorted(L["hist"], key=lambda h: h.get("tax_year", ""))]
        del L["private"]
    # lot history column names differ; record what was found
    if lot_hist and "tax_year" not in lot_hist[0]:
        gaps.append(("lots", "lot-history.csv columns: " + ", ".join(lot_hist[0].keys())))

    # ------------------------------------------------ write
    for x in P.values():
        x["tags"] = sorted(x["tags"])
    meta = {
        "built": __import__("datetime").date.today().isoformat(), "public": False,
        "counts": {"people": len(P), "firms": len(FIRM), "lots": len(LOT),
                   "applications": sum(1 for p in PROJ.values() if p["k"] == "application"),
                   "ordinances": sum(1 for p in PROJ.values() if p["k"] == "ordinance"),
                   "resolutions": sum(1 for p in PROJ.values() if p["k"] == "resolution"),
                   "plans": sum(1 for p in PROJ.values() if p["k"] == "plan or study"),
                   "areas": sum(1 for p in PROJ.values() if p["k"] == "redevelopment area"),
                   "votes": len(V), "gifts": len(G), "permits": sum(len(L["permits"]) for L in LOT.values()),
                   "transcript_paragraphs": len(TR)},
        "gaps": gaps,
        "stats": {"individual_gifts_not_matched_to_register": unmatched_donor_people,
                  "rda_lines_without_url": missing_rda_url,
                  "recipients_matched": {k: v for k, v in recip_person.items()}},
    }
    emit(OUT, sorted(P.values(), key=lambda x: x["name"].lower()), sorted(FIRM.values(), key=lambda x: x["name"].lower()),
         sorted(LOT.values(), key=lambda x: (-int(x["napps"] or 0), x["pin"])), sorted(PROJ.values(), key=lambda x: x["h"]),
         V, G, meta)
    # Sprint 5 (wider sources): private edition only. Writes out/data/wider.json from private/civic-web/wider/.
    sys.path.insert(0, str(CW / "wider" / "tools"))
    import site_wider
    print("wider:", json.dumps(site_wider.build(DATA, set(P), set(FIRM))))
    print(json.dumps(meta["counts"], indent=1))
    print("gaps noted:", len(gaps))
    for g in gaps[:40]:
        print("  ", g)

    # ------------------------------------------------ public edition (Steve's decision, 4 Dec 2026:
    # firm and project pages only; no person or property pages, no private individuals' names,
    # no "worth checking" items or sprint-report notes)
    import copy
    indiv = {r["applicant"].strip() for r in apps_lot if not is_org(r["applicant"]) and len(r["applicant"].strip()) >= 5}
    indiv_re = re.compile("|".join(re.escape(n) for n in sorted(indiv, key=len, reverse=True)), re.I) if indiv else None

    def scrub(t):
        return indiv_re.sub("[private applicant]", t or "") if indiv_re else (t or "")

    donor_people_names = {g["donor"] for g in G if g["kind"] in ("Individual", "Not Provided", "official")
                          and not is_org(g["donor"])}
    PUBPROJ = {}
    for h, p in PROJ.items():
        if p["k"] == "application" and not p["org"]:
            continue
        q = copy.deepcopy(p)
        q["find"] = []
        if q.get("note"):
            q["note"] = scrub(q["note"])
        PUBPROJ[h] = q
    for q in PUBPROJ.values():
        if q["k"] == "redevelopment area":
            q["apps"] = [a for a in q["apps"] if a in PUBPROJ]
    used = set()
    PUBFIRM = []
    for f in sorted(FIRM.values(), key=lambda x: x["name"].lower()):
        q = copy.deepcopy(f)
        q["rep"], q["worth"], q["people"] = "", [], []
        q["sp"] = [x for x in q["sp"] if x not in donor_people_names]
        q["notes"] = scrub(q["notes"])
        q["roles"] = [dict(r, ev=scrub(r["ev"])) for r in q["roles"] if not r["st"].startswith("ELEC")]
        q["appts"] = [dict(a, ev=scrub(a["ev"])) for a in q["appts"]]
        q["apps"] = [a for a in q["apps"] if a in PUBPROJ]
        used |= set(q["gifts"])
        PUBFIRM.append(q)
    PUBG = []
    for i, g in enumerate(G):
        if i not in used:
            PUBG.append(None)
            continue
        q = dict(g, by="", to_p="")
        if g["kind"] in ("Individual", "Not Provided") or g["fb"].startswith("gift by an individual"):
            q["donor"] = "An individual (name left off)"
        PUBG.append(q)
    pmeta = dict(meta, public=True, gaps=[], stats={})
    pmeta["counts"] = dict(meta["counts"], people=0, lots=0, permits=0,
                           applications=sum(1 for p in PUBPROJ.values() if p["k"] == "application"))
    emit(SITE / "out-public", [], PUBFIRM, [], sorted(PUBPROJ.values(), key=lambda x: x["h"]), V, PUBG, pmeta)
    print("public edition:", json.dumps(pmeta["counts"]))
    if "--export-repo" in sys.argv:
        export_repo(PUBFIRM, PUBG, appts, scrub, bids)


def write_csv(path, header, recs):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(recs)
    print(f"  {path.relative_to(ROOT)}: {len(recs)} rows")


def export_repo(firms_, gifts_, appts, scrub, bids):
    """Write the public civic-web/ folder of the library (Steve's decision, 4 Dec 2026): the public
    edition of the site plus the firm-side tables behind it. Land tables are already public in land/.
    civic-web/README.md is written by hand and left alone."""
    dest = ROOT / "civic-web"
    for sub in ("site", "data", "scripts"):
        if (dest / sub).exists():
            shutil.rmtree(dest / sub)
    shutil.copytree(SITE / "out-public", dest / "site")
    (dest / "data").mkdir(parents=True)
    (dest / "scripts").mkdir()
    shutil.copy(SITE / "build_site.py", dest / "scripts" / "build_site.py")
    shutil.copy(SITE / "app.html", dest / "scripts" / "app.html")
    D = dest / "data"
    write_csv(D / "firms.csv",
              ["firm_id", "name", "kind", "township_roles (role, body, years, process as written)", "appointment_records",
               "elec_gifts_total", "notes"],
              [[f["id"], f["name"], f["kind"], f["roles_sum"], len(f["appts"]), f["gt"], f["notes"]] for f in firms_])
    write_csv(D / "appointments.csv",
              ["year", "date", "body", "firm_id", "firm_as_written", "person_named", "role", "process_as_written",
               "amount_not_to_exceed", "contract_no", "resolution_no", "action", "source_document", "page", "page_link",
               "words_in_the_record"],
              [[a["year"], a["date"], a["body"], a["firm_id"], a["firm_as_written"], a["person"], a["role"], a["award_type"],
                a["amount_nte"], a["contract_no"], a["resolution_no"], a["action"], a["source_doc"], a["page"],
                a["page_link"], scrub(a["evidence"])] for a in appts])
    gift_rows = []
    for f in firms_:
        for i in f["gifts"]:
            g = gifts_[i]
            if g:
                gift_rows.append([g["d"], f"{g['amt']:.2f}", g["donor"], g["kind"], g["to"], g["el"], f["id"], g["fb"], g["u"]])
    write_csv(D / "campaign-gifts-tied-to-firms.csv",
              ["date", "amount", "donor (individuals' names left off)", "donor_kind", "recipient", "election", "firm_id",
               "how_tied", "elec_link"], sorted(gift_rows))
    pay = []
    for f in firms_:
        P_ = f["pay"] or {}
        for x in P_.get("twp", []):
            pay.append([f["id"], "Township Council bill list", x["d"], x["v"], f"{x['a']:.2f}", x["pg"], x["u"]])
        for x in P_.get("rda", []):
            pay.append([f["id"], "Redevelopment Agency bill list (scan; partly read)", x["d"], x["v"], f"{x['a']:.2f}", x["pg"], x["u"]])
    write_csv(D / "payments-matched-to-firms.csv",
              ["firm_id", "source", "list_date", "vendor_as_printed", "amount", "page", "link"], sorted(pay))
    mua = []
    for f in firms_:
        for m in (f["pay"] or {}).get("mua", []):
            for y in m["yrs"]:
                mua.append([f["id"], m["v"], y["y"], y["u"]])
    write_csv(D / "mua-vendors-17500-matched-to-firms.csv",
              ["firm_id", "vendor_as_listed", "fiscal_year_ending_may_31", "list_link"], sorted(mua))
    write_csv(D / "bids.csv", list(bids[0].keys()), [list(b.values()) for b in bids])


def emit(out, people_, firms_, lots_, projects_, votes_, gifts_, meta):
    data = out / "data"
    if out.exists():
        shutil.rmtree(out)
    data.mkdir(parents=True)

    def dump(name, recs):
        with open(data / name, "w", encoding="utf-8") as f:
            f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"), default=sorted) for r in recs) + "\n]\n")

    dump("people.json", people_)
    dump("firms.json", firms_)
    dump("lots.json", lots_)
    dump("projects.json", projects_)
    dump("votes.json", votes_)
    dump("gifts.json", gifts_)
    (data / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    shutil.copy(SITE / "app.html", out / "index.html")
    for f in sorted(data.iterdir()):
        print(f"  {out.name}/{f.name:16} {f.stat().st_size/1e6:6.2f} MB")

if __name__ == "__main__":
    sys.exit(main())
