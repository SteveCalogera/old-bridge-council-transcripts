"""Extract Planning/Zoning applications with block and lot from the board records.

Reads boards/planning-board and boards/zoning-board (records + transcripts),
writes to private/civic-web/land/.
"""
import re, csv, os, glob, collections, sys

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, 'private/civic-web/land')
GH = 'https://github.com/SteveCalogera/old-bridge-public-meetings/blob/main/'

APP = re.compile(r'(?<![\d.])#?\s?(\d{1,3})\s?[-–]\s?(20\d{2}|\d{2})\s?(PA|ZA|P|Z)(?![a-z])', re.I)
# block/lot: "Block 8003 Lot 12.11", "Bl: 15524 Lot: 190", "Block: 9000 Lots 42.22, 42.23", "Block 39, Lots 128 & 140"
BL = re.compile(
    r'\b(?:block|blk|bl)\s*[:.#]?\s*(\d{1,5}(?:\s?\.\s?\d{1,3})?)\s*[,;]?\s*'
    r'(?:,?\s*)(?:lots?|lt)\s*[:.#]?\s*'
    r'((?:\d{1,4}(?:\s?\.\s?\d{1,3})?[a-z]?(?:\s*(?:,|&|and|\+|/)\s*)?)+)', re.I)
DECISIONS = ['WITHDRAWN', 'DENIED', 'DISMISSED', 'APPROVED', 'MEMORIALIZED', 'ADOPTED', 'GRANTED',
             'DEEMED COMPLETE', 'DEEMED INCOMPLETE', 'ADJOURNED', 'CARRIED', 'TABLED', 'HEARD', 'POSTPONED']
FINAL = {'WITHDRAWN', 'DENIED', 'DISMISSED', 'APPROVED', 'GRANTED'}
KIND = re.compile(r'(Summary of Action|Agenda|Minutes|Transcript|Resolution[s]?)\.md$')


def norm_app(n, y, s):
    y = int(y)
    if y < 100:
        y += 2000
    return f'{int(n)}-{y}{s.upper()}'


def norm_num(x):
    """'1 1' -> '11'? no: OCR '1 1' is ambiguous; '12 . 11' -> '12.11'. Strip leading zeros."""
    x = re.sub(r'\s*\.\s*', '.', x.strip())
    x = x.replace(' ', '')
    if '.' in x:
        a, b = x.split('.', 1)
        a = a.lstrip('0') or '0'
        b = b.rstrip('0') if False else b  # keep qualifier digits as written (12.11 vs 12.1 differ)
        return f'{a}.{b}'
    return x.lstrip('0') or '0'


def parse_lots(s):
    s = re.sub(r'\band\b', ',', s, flags=re.I)
    parts = re.split(r'\s*(?:,|&|\+|/)\s*', s)
    out = []
    for p in parts:
        p = p.strip().rstrip('.')
        if re.fullmatch(r'\d{1,4}(?:\s?\.\s?\d{1,3})?[a-z]?', p, re.I):
            out.append(norm_num(p))
    return out


PIPE = re.compile(r'\bBlocks?\s*:?\s*((?:\d{1,5}(?:\.\d{1,3})?\s*\|\s*)+\d{1,5}(?:\.\d{1,3})?)\s*\n\s*Lots?\s*:?\s*((?:[\d.,& ]+\|\s*)+[\d.,& ]+)', re.I)


def blocklots(text):
    res = []
    for m in PIPE.finditer(text):
        bs = [b.strip() for b in m.group(1).split('|')]
        ls = [l.strip() for l in m.group(2).split('|')]
        for b, l in zip(bs, ls):
            for lot in parse_lots(l):
                res.append((norm_num(b), lot))
        text = text.replace(m.group(0), ' ')
    for m in BL.finditer(text):
        blk = norm_num(m.group(1))
        for lot in parse_lots(m.group(2)):
            res.append((blk, lot))
    return res


def pages(path):
    """Yield (page_url, lines) for a record file; transcripts yield one chunk."""
    cur, buf = None, []
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'## \[Page (\d+)\]\((\S+?)\)', line)
        if m:
            if buf:
                yield cur, buf
            cur, buf = m.group(2), []
            continue
        buf.append(line.rstrip('\n'))
    if buf:
        yield cur, buf


def doc_info(path):
    rel = os.path.relpath(path, ROOT)
    board = 'Planning' if '/planning-board/' in path else 'Zoning'
    fn = os.path.basename(path)
    date = fn[:10]
    km = KIND.search(fn)
    kind = km.group(1) if km else 'Other'
    return rel, board, date, kind


rows = []  # one per (application, document, page) mention in records
files = sorted(glob.glob(os.path.join(ROOT, 'boards/planning-board/*/*.md')) +
               glob.glob(os.path.join(ROOT, 'boards/zoning-board/*/*.md')))
for path in files:
    rel, board, date, kind = doc_info(path)
    if kind == 'Transcript':
        continue
    for purl, lines in pages(path):
        # find header lines that start with an application number
        idx = []
        for i, l in enumerate(lines):
            m = APP.match(l.strip())
            if m:
                idx.append((i, m))
        for k, (i, m) in enumerate(idx):
            app = norm_app(*m.groups())
            end = idx[k + 1][0] if k + 1 < len(idx) else min(len(lines), i + 16)
            end = min(end, i + 16)
            win = lines[i:end]
            tail = m.string[m.end():]
            if re.search(r'…|\.{4,}', tail) or any(re.search(r'\b' + d + r'\b', tail.upper()) for d in DECISIONS):
                win = [lines[i]]  # one-line item (resolution lists): don't read the next item's outcome
            txt = '\n'.join(win)
            rest = m.string[m.end():].strip()
            applicant = re.split(r'\(|…|\.{3,}|\s{3,}', rest)[0].strip(' -–:') if rest else ''
            if not applicant:
                for l in win[1:4]:
                    l = l.strip()
                    if l and re.search(r'[A-Za-z]{2}', l) and not re.match(r'(?i)(zone|block|bl[: ]|lots?\b|[“"]?[cd][”"]? variance|\d+\s*$|\(|certified|expiration|memorialized|approved|adjourned|carried)', l):
                        applicant = l
                        break
            bls = blocklots(txt)
            # outcomes are printed in capitals; order them by where they appear
            # (older records use Title Case at the start of a line or after a gap / dotted leader)
            found = []
            for d in DECISIONS:
                mm = re.search(r'(?<![A-Za-z])' + d + r'(?![A-Za-z])', txt) or re.search(
                    r'(?im)(?:^|\s{2,}|[….]{2,}|\*)\s*(' + d + r')(?![A-Za-z])', txt)
                if mm:
                    found.append((mm.start(), d))
            decs = [d for _, d in sorted(found)]
            addr = ''
            am = re.search(r'^\s*(\d{1,5}[A-Z]?\s+[A-Z0-9][\w .\'-]*?(?:Road|Rd|Street|St|Avenue|Ave|Lane|Ln|Drive|Dr|Court|Ct|Place|Pl|Boulevard|Blvd|Highway|Hwy|HWY|Route|Rt|RT|Turnpike|Tpke|Way|Circle|Terrace|Parkway|Pkwy|U\.?S\.? ?\d+|9|18|34|35|516|520)\b\.?)', txt, re.M | re.I)
            if am:
                addr = am.group(1).strip()
            rows.append(dict(app=app, board=board, date=date, kind=kind, doc=rel, page=purl or '',
                             applicant=applicant[:120], blocklots=';'.join(f'{b}|{l}' for b, l in bls),
                             address=addr, decisions=';'.join(decs)))

# transcript mentions for the indexed applications (fallback for block/lot)
idx_apps = {}
for board, f in [('Planning', 'boards/planning-board/applications.md'), ('Zoning', 'boards/zoning-board/applications.md')]:
    cur = None
    for line in open(os.path.join(ROOT, f), encoding='utf-8'):
        m = re.match(r'## #(\d+)-(\d{4})([PZ]A?)', line)
        if m:
            cur = norm_app(*m.groups())
            idx_apps[cur] = dict(board=board, mentions=[])
        elif cur and line.startswith('- **'):
            idx_apps[cur]['mentions'].append(line.strip())

trows = []
for app, info in idx_apps.items():
    for ment in info['mentions']:
        tm = re.search(r'\]\(((?:\d{4})/[^)]+Transcript\.md)\)', ment)
        tsm = re.search(r'\[(\d\d:\d\d:\d\d)\]\((https://youtu[^)]+)\)', ment)
        date = re.search(r'\*\*(\d{4}-\d\d-\d\d)\*\*', ment).group(1)
        snippet = ment.split(': "', 1)[-1]
        bls = blocklots(snippet)
        # also read the transcript paragraph around the timestamp for "block ... lot ..."
        if tm and not bls:
            bdir = 'planning-board' if info['board'] == 'Planning' else 'zoning-board'
            tp = os.path.join(ROOT, 'boards', bdir, tm.group(1).replace('%20', ' '))
            if os.path.exists(tp) and tsm:
                t = open(tp, encoding='utf-8').read()
                pos = t.find(tsm.group(2))
                if pos >= 0:
                    seg = t[pos:pos + 1500]
                    num = APP.search(seg)
                    bls = blocklots(seg)
        trows.append(dict(app=app, board=info['board'], date=date, kind='Transcript',
                          doc=(f"boards/{'planning-board' if info['board']=='Planning' else 'zoning-board'}/" + tm.group(1).replace('%20', ' ')) if tm else '',
                          page=tsm.group(2) if tsm else '', applicant='', address='',
                          blocklots=';'.join(f'{b}|{l}' for b, l in bls), decisions=''))

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'raw/application-mentions.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows + trows)
print('record mentions', len(rows), 'apps', len({r['app'] for r in rows}), 'transcript mentions', len(trows))
