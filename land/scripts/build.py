"""Build the land spine CSVs in private/civic-web/land/ from the raw downloads and board records."""
import csv, json, glob, re, os, sys, collections, datetime

ROOT = sys.argv[1]
LAND = os.path.join(ROOT, 'private/civic-web/land')
RAW = os.path.join(LAND, 'raw')
sys.path.insert(0, 'private/civic-web/land/scripts')
from apps import blocklots, norm_num  # noqa: E402  (apps.py runs on import; cheap)

# ---------------------------------------------------------------- parcels
CLASS = {'1': 'Vacant land', '2': 'Residential (4 families or fewer)', '3A': 'Farm (regular)', '3B': 'Farm (qualified)',
         '4A': 'Commercial', '4B': 'Industrial', '4C': 'Apartment', '5A': 'Railroad class I', '5B': 'Railroad class II',
         '6A': 'Telephone/telegraph', '6B': 'Petroleum refinery', '15A': 'Public school', '15B': 'Other school',
         '15C': 'Public property', '15D': 'Church and charitable', '15E': 'Cemetery and graveyard', '15F': 'Other exempt'}

parcels = {}
for f in glob.glob(os.path.join(RAW, 'njgin-*.json')):
    d = json.load(open(f))
    for x in d.get('features', []):
        a = x['attributes']
        parcels[a['OBJECTID']] = a
parcels = list(parcels.values())


def yymmdd(s):
    s = (s or '').strip()
    if not re.fullmatch(r'\d{6}', s):
        return ''
    yy, mm, dd = int(s[:2]), s[2:4], s[4:]
    y = 2000 + yy if yy <= 26 else 1900 + yy
    return f'{y}-{mm}-{dd}'


PIN = {}          # full PAMS_PIN -> row
BASE = collections.defaultdict(list)  # 1215_block_lot (no qualifier) -> pins
BLOCKS = set()
out = []
for a in sorted(parcels, key=lambda a: a['PAMS_PIN']):
    pin = a['PAMS_PIN']
    blk, lot, q = a['PCLBLOCK'], a['PCLLOT'], (a['PCLQCODE'] or '').strip()
    base = f'1215_{blk}_{lot}'
    PIN[pin] = a
    BASE[base].append(pin)
    BLOCKS.add(blk)
    out.append({
        'pams_pin': pin, 'block': blk, 'lot': lot, 'qualifier': q,
        'property_location': a['PROP_LOC'] or '', 'property_class': a['PROP_CLASS'] or '',
        'class_description': CLASS.get(a['PROP_CLASS'] or '', ''),
        'land_value': a['LAND_VAL'], 'improvement_value': a['IMPRVT_VAL'], 'net_assessed_value': a['NET_VALUE'],
        'last_year_tax': a['LAST_YR_TX'], 'building_description': a['BLDG_DESC'] or '', 'land_description': a['LAND_DESC'] or '',
        'acres': round(a['CALC_ACRE'], 3) if a['CALC_ACRE'] else '', 'year_built': a['YR_CONSTR'] or '',
        'last_deed_date': yymmdd(a['DEED_DATE']), 'last_deed_book': a['DEED_BOOK'] or '', 'last_deed_page': a['DEED_PAGE'] or '',
        'last_sale_price': a['SALE_PRICE'] if a['SALE_PRICE'] else '', 'sales_code': a['SALES_CODE'] or '',
        'dwellings': a['DWELL'] or '', 'additional_lots': ' '.join(x for x in [a['ADD_LOTS1'], a['ADD_LOTS2']] if x),
        'facility_name': a['FAC_NAME'] or '', 'property_use': a['PROP_USE'] or '',
        'owner_name': '',  # blank in the state's public composite
        'owner_mailing_address': a['ST_ADDRESS'] or '', 'owner_city_state': a['CITY_STATE'] or '', 'owner_zip': a['ZIP_CODE'] or '',
        'source': 'NJGIN Parcels and MOD-IV Composite (NJOGIS), Parcels_Composite_NJ_WM layer 0',
    })
FIELDS_P = list(out[0].keys())
with open(os.path.join(LAND, 'parcels.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS_P); w.writeheader(); w.writerows(out)
PARCEL_ROW = {r['pams_pin']: r for r in out}


# ---------------------------------------------------------------- lot matching
def clean_num(x):
    x = (x or '').strip().upper()
    x = re.sub(r'\s*\.\s*', '.', x)
    x = re.sub(r'^0+(?=\d)', '', x)
    if re.fullmatch(r'\d+\.0+', x):
        x = x.split('.')[0]
    return x


def match(block, lot):
    """Return (pams_pin, how). pams_pin is the state's key when found."""
    b, l = clean_num(block), clean_num(lot)
    raw = f'1215_{(block or "").strip()}_{(lot or "").strip()}'
    if raw in PIN:
        return raw, 'exact'
    key = f'1215_{b}_{l}'
    if key in PIN:
        return key, 'normalized'
    if key in BASE:
        return key, f'qualifier ({len(BASE[key])} units)'
    # "1.11 & 3", "1.11,3", "16 and 17"
    parts = [clean_num(p) for p in re.split(r'\s*(?:&|,|AND|/|\+)\s*', l) if p.strip()]
    if len(parts) > 1:
        k2 = f'1215_{b}_{parts[0]}'
        if k2 in PIN or k2 in BASE:
            return k2, f'first of several lots ({l})'
    # space inside a number: OCR "1 1" -> "11"
    if ' ' in l:
        k3 = f'1215_{b}_{l.replace(" ", "")}'
        if k3 in PIN or k3 in BASE:
            return k3, 'space removed (check)'
    if b in BLOCKS:
        return key, 'block exists, lot not on current list'
    return key, 'not found'


# ---------------------------------------------------------------- permits
prow = []
for r in csv.DictReader(open(os.path.join(RAW, 'permits-w9se-dmra.csv'))):
    pin, how = match(r['block'], r['lot'])
    def num(k):
        try:
            return float(r[k]) if r[k] != '' else ''
        except ValueError:
            return ''
    prow.append({
        'pams_pin': pin, 'parcel_match': how, 'block': r['block'], 'lot': r['lot'],
        'permit_no': r['permitno'], 'permit_date': r['permitdate'][:10], 'status': r['permitstatusdesc'],
        'cert_date': (r['certdate'] or '')[:10], 'cert_type': r['certtypedesc'],
        'permit_type': r['permittypedesc'], 'use_group': r['usegroup'], 'use_group_description': r['usegroupdesc'],
        'census_description': r['censusdesc'], 'construction_cost': r['constcost'], 'square_feet': r['squarefeet'],
        'units_gained_sale': r['salegained'], 'units_gained_rent': r['rentgained'], 'total_fee': r['totalfee'],
        'property_location': PARCEL_ROW.get(pin, {}).get('property_location', ''),
        'property_class': PARCEL_ROW.get(pin, {}).get('property_class', ''),
        'record_id': r['pk'], 'source_processed': r['processdate'][:10],
    })
prow.sort(key=lambda x: (x['permit_date'], x['permit_no']))
with open(os.path.join(LAND, 'permits.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(prow[0].keys())); w.writeheader(); w.writerows(prow)

# ---------------------------------------------------------------- applications
ments = list(csv.DictReader(open(os.path.join(RAW, 'application-mentions.csv'))))
GH = 'https://github.com/SteveCalogera/old-bridge-public-meetings/blob/main/'
idx_apps = set()
for f in ['boards/planning-board/applications.md', 'boards/zoning-board/applications.md']:
    for line in open(os.path.join(ROOT, f)):
        m = re.match(r'## #(\d+)-(\d{4})([PZ]A?)', line)
        if m:
            idx_apps.add(f'{int(m.group(1))}-{m.group(2)}{m.group(3)}')
# known transcript mishearing in the index
INDEX_NOTE = {'37-2004P': 'Index entry is a mishearing of 37-2024P (Fox Houses, LLC); see that row.',
              '25-2025P': 'Transcript says "29-25-2025p"; the record is 29-2025P (SEGME, JBN Property, LLC); see that row.',
              '0-2026P': 'Transcript says "0-2026p Wawa Inc."; records list Wawa as 4-2026P; see that row.',
              '59-2024P': 'Block and lot taken from the hearing agenda of 2025-07-24, which numbers the same Thakkar Properties application 59-2023P; the 2025-11-13 resolution list numbers it 59-2024P. One of the two is a township typo.',
              '35-2025Z': 'The hearing agenda (2026-04-16) leaves the block, lot and address line blank for this applicant, unlike the others. Possibly withheld deliberately (for example under Daniel\'s Law): do not try to fill it in.',
              '31-2020Z':'Only cited by an applicant\'s planner in 2026 as an earlier approval near 43 and 45 Sunset; not in the 2016-2026 records as a hearing.'}
BORROW = {'59-2024P': '59-2023P'}
FINAL = ['WITHDRAWN', 'DENIED', 'DISMISSED', 'APPROVED']
by = collections.defaultdict(list)
for m in ments:
    by[m['app']].append(m)

arows = []
lot_apps = collections.defaultdict(set)
for app in sorted(set(by) | idx_apps, key=lambda a: (a[-1] if a[-1] in 'PZ' else a[-2], int(re.search(r'-(\d{4})', a).group(1)), int(a.split('-')[0]))):
    ms = by.get(app, [])
    rec = [m for m in ms if m['kind'] != 'Transcript']
    tr = [m for m in ms if m['kind'] == 'Transcript']
    board = (rec or tr or [{'board': 'Planning' if 'P' in app else 'Zoning'}])[0]['board']
    # block/lot pairs, counted by number of documents that state them
    cnt = collections.Counter()
    cite = {}
    for m in sorted(rec, key=lambda m: m['date']):
        for bl in set(filter(None, m['blocklots'].split(';'))):
            cnt[bl] += 1
            cite.setdefault(bl, m)
    src = 'records'
    if not cnt and app in BORROW:
        for m in by.get(BORROW[app], []):
            if m['kind'] != 'Transcript':
                for bl in set(filter(None, m['blocklots'].split(';'))):
                    cnt[bl] += 1; cite.setdefault(bl, m)
        src = f'records (filed as {BORROW[app]})'
    if not cnt:
        for m in tr:
            for bl in set(filter(None, m['blocklots'].split(';'))):
                cnt[bl] += 1; cite.setdefault(bl, m)
        src = 'transcript' if cnt else ''
    top = max(cnt.values()) if cnt else 0
    keep = [bl for bl, c in cnt.items() if c >= max(1, top // 3)]
    names = collections.Counter(re.sub(r'\s+', ' ', m['applicant']).strip(' ,.') for m in rec if m['applicant'] and re.search(r'[A-Za-z]{2}', m['applicant']) and not re.match(r'(?i)[\[(]|(memorialized|approved|adjourned|carried|resolution|c variance|d variance)\b', m['applicant'].strip(' “"')))
    applicant = names.most_common(1)[0][0] if names else ''
    addrs = collections.Counter(m['address'] for m in rec if m['address'])
    address = addrs.most_common(1)[0][0] if addrs else ''
    # decision: latest final word in a Summary of Action or Minutes, else latest status
    dec, dec_m = '', None
    for m in sorted(rec, key=lambda m: (m['date'], m['kind'] == 'Summary of Action')):
        ds = m['decisions'].split(';') if m['decisions'] else []
        fin = [d for d in ds if d in FINAL]
        if fin and m['kind'] in ('Summary of Action', 'Minutes'):
            dec, dec_m = fin[0], m
    status, st_m = '', None
    for m in sorted(rec, key=lambda m: m['date']):
        if m['decisions']:
            status, st_m = m['decisions'].split(';')[0], m
    dates = sorted({m['date'] for m in ms})
    pins = []
    for bl in keep:
        b, l = bl.split('|')
        pin, how = match(b, l)
        pins.append((b, l, pin, how, cite[bl]))
    if not pins:
        pins = [('', '', '', '', None)]
    for b, l, pin, how, cm in pins:
        if pin:
            lot_apps[pin].add(app)
        def link(m):
            if not m:
                return ''
            return m['page'] or (GH + m['doc'].replace(' ', '%20'))
        arows.append({
            'application': app, 'board': board, 'in_transcript_index': 'yes' if app in idx_apps else '',
            'applicant': applicant, 'address_as_written': address, 'block': b, 'lot': l, 'pams_pin': pin, 'parcel_match': how,
            'block_lot_source': src, 'block_lot_doc': cm['doc'] if cm else '', 'block_lot_page': link(cm),
            'block_lot_doc_count': cnt.get(f'{b}|{l}', '') if b else '',
            'decision': dec, 'decision_date': dec_m['date'] if dec_m else '', 'decision_doc': dec_m['doc'] if dec_m else '',
            'decision_page': link(dec_m), 'latest_status': status, 'latest_status_date': st_m['date'] if st_m else '',
            'first_seen': dates[0] if dates else '', 'last_seen': dates[-1] if dates else '',
            'record_mentions': len(rec), 'transcript_mentions': len(tr), 'note': INDEX_NOTE.get(app, ''),
        })
with open(os.path.join(LAND, 'applications-by-lot.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(arows[0].keys())); w.writeheader(); w.writerows(arows)

json.dump({k: sorted(v) for k, v in lot_apps.items()}, open(os.path.join(RAW, 'lot-apps.json'), 'w'))
print('parcels', len(out), 'permits', len(prow), 'application rows', len(arows), 'apps', len({r['application'] for r in arows}))
print('permit match', collections.Counter(r['parcel_match'].split(' (')[0] for r in prow))
print('app match', collections.Counter(r['parcel_match'].split(' (')[0] for r in arows))
