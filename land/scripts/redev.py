"""Build private/civic-web/land/redevelopment.csv."""
import csv, re, os, sys, glob, collections
ROOT = sys.argv[1]
sys.argv = [sys.argv[0], ROOT]
sys.path.insert(0, 'private/civic-web/land/scripts')
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import build  # parcels + match()  (rebuilds the other CSVs; harmless)
from apps import blocklots

LAND = os.path.join(ROOT, 'private/civic-web/land')
AREAS = [('Crossroads', r'crossroads|block 20000|lot 79\.11|21001'), ('200 Laurence Parkway', r'laurence p'),
         ('Jake Brown Road / US 9 / White Oak Lane', r'jake brown|white oak|segme|golf course|\bGC\b'),
         ('Global Landfill', r'global landfill|ac power'), ('Old Matawan Road', r'old matawan|VOB'),
         ('Water Works Road', r'water works'), ('Runyon', r'runyon|manzo'), ('Raceway Park', r'raceway|englishtown'),
         ('Trekton Square', r'trekton'), ('Mannino Park Tract', r'mannino'), ('Route 35 Intersection', r'route 35|rt\.? 35'),
         ('Old Bridge Landfill (Sommer property)', r'sommer'), ('Old Bridge Golf Course', r'golf course')]


def area_of(text):
    for name, pat in AREAS:
        if re.search(pat, text, re.I):
            return name
    return ''


ORD_META = {  # filename prefix -> (area, type, entity)
    '2023-11-Water': ('Water Works Road 2', 'redevelopment plan (document)', ''),
    'O2022-15': ('Jake Brown Road / US 9 / White Oak Lane', 'sale of township land', 'Segme Old Bridge GC Urban Renewal LLC'),
    'O2022-16': ('Global Landfill', 'redevelopment plan adopted', ''),
    'O2022-26': ('Crossroads', 'sale of township land', 'Urban Renewal Entity LLC (see ordinance)'),
    'O2022-32': ('Old Bridge Golf Course', 'redevelopment plan rescinded', ''),
    'O2022-39': ('Global Landfill', 'financial agreement (PILOT)', 'AC Power'),
    'O24-16': ('', 'rezoning (OG-1 to EDO-1)', ''),
    'O25-06': ('Crossroads', 'redevelopment plan amended', ''),
    'O25-15': ('Jake Brown Road / US 9 / White Oak Lane', 'redevelopment plan amended', ''),
    'O25-21': ('Jake Brown Road / US 9 / White Oak Lane', 'redevelopment plan amended', ''),
    'O25-24': ('Old Matawan Road', 'financial agreement (PILOT)', 'VOB III'),
    'O26-01': ('Raceway Park', 'redevelopment plan adopted', ''),
    'O26-15': ('Runyon', 'financial agreement (PILOT)', 'BH Manzo Boulevard Urban Renewal'),
    'O26-17': ('Trekton Square', 'redevelopment plan adopted; zoning map amended', ''),
    'O26-22': ('', 'rezoning (Inclusionary Housing Zone 3)', ''),
    'O26-23': ('200 Laurence Parkway', 'redevelopment plan amended', ''),
    'Ordinance-2021-18': ('Jake Brown Road / US 9 / White Oak Lane', 'redevelopment plan adopted', ''),
    'Ordinance-2021-19': ('200 Laurence Parkway', 'redevelopment plan adopted (replaces 2016-01)', ''),
    'Ordinance-2022-11': ('Jake Brown Road / US 9 / White Oak Lane', 'redevelopment plan amended', ''),
    'Ordinance-2022-14': ('Jake Brown Road / US 9 / White Oak Lane', 'financial agreement (PILOT)', 'Segme'),
    'Ordinance-2023-06': ('Old Bridge Golf Course', 'golf course facility ordinance', ''),
    'Ordinance-2023-10': ('', 'rezoning (to R-120)', ''),
    'Ordinance-2023-12': ('Water Works Road 2', 'redevelopment plan adopted', ''),
    'Ordinance-2023-15': ('Old Matawan Road 1', 'redevelopment plan adopted; zoning map amended', ''),
    'Ordinance-2023-16': ('', 'right-of-way deed accepted', '2G Poor Farm LLC'),
}
SKIP = ('O25-19', 'Ordinance-No-2023-21')


def doc_pairs(path):
    """(page, block, lot, context) from a text file with '=== Page N' markers."""
    txt = open(path, encoding='utf-8', errors='replace').read()
    res = []
    for part in re.split(r'\n=== Page ', txt)[1:]:
        m = re.match(r'(\d+)( \(OCR\))?', part)
        pg, ocr = int(m.group(1)), bool(m.group(2))
        body = part[m.end():]
        flat = re.sub(r'\s+', ' ', body)
        for bm in re.finditer(r'(?i)\bblocks?\b', flat):
            seg = flat[bm.start():bm.start() + 260]
            for b, l in blocklots(seg[:seg.lower().find('block', 6) if seg.lower().find('block', 6) > 0 else len(seg)]):
                ctx = flat[max(0, bm.start() - 90):bm.start() + 140]
                res.append((pg, ocr, b, l, ctx))
    return res


def norm_ord(n):
    m = re.match(r'(\d{2,4})-(\d{1,3})$', n.strip())
    if not m:
        return None
    y = int(m.group(1)); y = y + 2000 if y < 100 else y
    return (y, int(m.group(2)))


votes = list(csv.DictReader(open(os.path.join(ROOT, 'boards/council/votes.csv'))))
ORD_VOTES = collections.defaultdict(list)
for v in votes:
    if v['type'] == 'Ordinance' and norm_ord(v['number']):
        ORD_VOTES[norm_ord(v['number'])].append(v)

rows = []
seen = set()


def add(area, itype, instrument, date, entity, b, l, doc, url, ocr, ctx, votes_note=''):
    pin, how = build.match(b, l)
    key = (instrument, pin)
    if key in seen:
        return
    seen.add(key)
    rows.append({'area': area, 'action': itype, 'instrument': instrument, 'date': date, 'entity': entity,
                 'block': b, 'lot': l, 'pams_pin': pin, 'parcel_match': how,
                 'property_location': build.PARCEL_ROW.get(pin, {}).get('property_location', ''),
                 'source_document': doc, 'source_page': url, 'read_by_ocr': 'yes' if ocr else '',
                 'context': ctx.strip()[:230], 'council_votes': votes_note})


# 1. Council ordinances (PDF text)
olist = {r['file']: r for r in csv.DictReader(open(os.path.join(LAND, 'raw/ordinance-list.csv')))}
for f, meta in sorted(olist.items()):
    if f.startswith(SKIP):
        continue
    key = next((k for k in ORD_META if f.startswith(k)), None)
    area, itype, entity = ORD_META.get(key, ('', 'ordinance', ''))
    m = re.search(r'(?:^|[^\d])(20\d\d|2O\d\d|\d\d)-(\d{1,3})', meta['name'].replace('2O22', '2022'))
    num = f'{int(m.group(1)) + 2000 if len(m.group(1)) == 2 else m.group(1)}-{int(m.group(2)):02d}' if m else meta['name']
    vs = ORD_VOTES.get(norm_ord(num), []) if m else []
    vnote = '; '.join(f"{v['date']} {v['result']}" for v in vs)
    date = vs[-1]['date'] if vs else meta['year']
    txtp = os.path.join(LAND, 'pdfs/council-ordinances', f[:-4] + '.txt')
    pairs = doc_pairs(txtp) if os.path.exists(txtp) else []
    if not pairs:
        add(area, itype, f'Ordinance {num}', date, entity, '', '', meta['name'], meta['url'], False, 'no block/lot found in the text', vnote)
    for pg, ocr, b, l, ctx in pairs:
        add(area or area_of(ctx), itype, f'Ordinance {num}', date, entity, b, l, meta['name'], meta['url'] + f'#page={pg}', ocr, ctx, vnote)

# 2. Redevelopment plans and area-in-need studies (first 25 pages)
for line in open(os.path.join(LAND, 'raw/redevelopment-planning-list.tsv')):
    kind, name, url = line.rstrip('\n').split('\t')
    f = re.sub(r'[^A-Za-z0-9\n]', '-', name)[:80]
    txtp = os.path.join(LAND, 'pdfs/redevelopment-planning', f + '.txt')
    area = area_of(name) or name
    itype = 'redevelopment plan (document)' if kind == 'plan' else 'area in need of redevelopment study'
    if not os.path.exists(txtp):
        add(area, itype, name, '', '', '', '', name, url, False, 'text not read')
        continue
    pairs = doc_pairs(txtp)
    if not pairs:
        add(area, itype, name, '', '', '', '', name, url, False, 'no block/lot found in the first pages')
    for pg, ocr, b, l, ctx in pairs:
        add(area, itype, name, '', '', b, l, name, url + f'#page={pg}', ocr, ctx)

# 3. Council roll calls on redevelopment, PILOT, financial agreements (votes.csv), block/lot from the item text
K = re.compile(r'redevelop|\bpilot\b(?! program)|financial agreement|payment in lieu|urban renewal|area in need|tax abatement|long.term tax exemption', re.I)
NOISE = re.compile(r'appointment to redevelopment agency|redevelopment agency class|accounts payable|payroll', re.I)
for v in votes:
    t = v['title']
    if not K.search(t):
        continue
    # keep the part of the title that belongs to this item
    head = re.split(r'RESOLUTION NO\.? ?\d|ORDINANCE NO\.? ?\d', t)[0] if not t.upper().startswith('RESOLUTION NO') else t
    if not K.search(head) or NOISE.search(head):
        continue
    no = norm_ord(v['number']) if v['type'] == 'Ordinance' else None
    inst = f"Ordinance {no[0]}-{no[1]:02d}" if no else f"{v['type']} {v['number']}"
    area = area_of(head)
    itype = ('financial agreement (PILOT)' if re.search(r'financial agreement|pilot|payment in lieu|abatement|exemption', head, re.I)
             else 'area in need study/designation' if re.search(r'area in need|preliminary investigation', head, re.I)
             else 'redevelopment agreement/designation' if re.search(r'redevelopment agreement|designat|redeveloper', head, re.I)
             else 'redevelopment plan' if re.search(r'redevelopment plan', head, re.I) else 'redevelopment (other)')
    pairs = blocklots(head)
    src = 'boards/council/' + v['minutes']
    vnote = f"{v['date']} {v['result']}; ayes {v['ayes']}" + (f"; nays {v['nays']}" if v['nays'] else '') + (f"; abstain {v['abstain']}" if v['abstain'] else '')
    if not pairs:
        add(area, itype, inst, v['date'], '', '', '', src, v['pdf_page'], False, head[:230], vnote)
    for b, l in pairs:
        add(area, itype, inst, v['date'], '', b, l, src, v['pdf_page'], False, head[:230], vnote)

rows.sort(key=lambda r: (r['area'] or 'zz', r['date'] or '9999', r['instrument'], r['block'], r['lot']))
with open(os.path.join(LAND, 'redevelopment.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('rows', len(rows), 'with lots', sum(1 for r in rows if r['block']))
print(collections.Counter(r['area'] for r in rows).most_common())
print(collections.Counter(r['action'] for r in rows).most_common())
print(collections.Counter(r['parcel_match'].split(' (')[0] for r in rows if r['block']))
