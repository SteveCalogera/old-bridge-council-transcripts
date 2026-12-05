"""Year-by-year tax-list history (2016-2025) for the lots in lots-with-activity.csv.

Run from private/civic-web/land/ after add_rutgers.py:
    python3 -I scripts/history.py [rutgers-download.csv ...]
With download files given (Rutgers MOD-IV exports for Old Bridge), it first keeps only the
board lots' rows in raw/rutgers/history-2016-2025-board-lots.csv. Without, it reuses that file.
Writes lot-history.csv (one row per lot per year) and adds value and sale columns to
lots-with-activity.csv.
"""
import csv, sys, os, collections

RAW = 'raw/rutgers/history-2016-2025-board-lots.csv'
lots = list(csv.DictReader(open('lots-with-activity.csv')))
PINS = {r['pams_pin'] for r in lots}

if len(sys.argv) > 1:
    keep, fields = {}, None
    for src in sys.argv[1:]:
        rd = csv.DictReader(open(src, encoding='utf-8', errors='replace'))
        fields = fields or rd.fieldnames
        for r in rd:
            y = int(r['mod_iv_year'])
            if 2016 <= y <= 2025 and r['gis_pin'] in PINS:
                keep[(r['gis_pin'], y)] = r
    with open(RAW, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader()
        w.writerows(keep[k] for k in sorted(keep))

H = collections.defaultdict(dict)
for r in csv.DictReader(open(RAW, encoding='utf-8')):
    H[r['gis_pin']][int(r['mod_iv_year'])] = r


def num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def none_code(v):
    return '' if v in ('No Code', 'None', 'UNKNOWN', 'Unknown Code', '') else v


out = []
for pin in sorted(H):
    for y in sorted(H[pin]):
        r = H[pin][y]
        exem = '; '.join(f"{none_code(r[f'exempt_code_{i}_name'])} {r[f'exemption_amount_{i}']}".strip()
                         for i in range(1, 5) if none_code(r[f'exempt_code_{i}_name']))
        out.append({
            'pams_pin': pin, 'tax_year': y, 'block': r['property_id_blk'], 'lot': r['property_id_lot'],
            'qualifier': r['property_id_qualifier'], 'property_location': r['property_location'],
            'property_class': r['property_class'], 'class_description': r['property_class_code_name'],
            'zoning_on_tax_record': r['zoning'].strip(), 'building_description': r['building_description'],
            'year_built': r['year_constructed'] if r['year_constructed'] not in ('0', '0000') else '',
            'acres': r['calculated_acreage'], 'additional_lots': ' '.join(x for x in (r['additional_lots_1'], r['additional_lots_2']) if x),
            'land_value': r['land_value'], 'improvement_value': r['improvement_value'], 'net_taxable_value': r['net_taxable_value'],
            'last_year_total_tax': r['last_year_total_tax'],
            'deed_date': r['deed_date_MMDDYY'], 'deed_book': r['deed_book'], 'deed_page': r['deed_page'],
            'sale_price': r['sale_price'], 'sale_nonusable_code': r['sale_sr1a_non_usable_code'],
            'public_owner_type': none_code(r['epl_own_name_of_owner']), 'exempt_use': none_code(r['epl_use_name']),
            'exempt_description': none_code(r['epl_description_name']), 'exemptions_abatements': exem,
            'source': f'Rutgers N.J. MOD IV Historical Database, tax year {y}',
        })
with open('lot-history.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)

# summary columns on lots-with-activity.csv
NEW = ['net_value_2016', 'net_value_2025', 'value_change_2016_2025', 'sales_2016_2025', 'tax_list_changes_2016_2025']
fields = [f for f in lots[0].keys() if f not in NEW]
i = fields.index('net_assessed_value') + 1
fields[i:i] = NEW
stats = collections.Counter()
for p in lots:
    h = H.get(p['pams_pin'], {})
    v16 = num(h[2016]['net_taxable_value']) if 2016 in h else None
    v25 = num(h[2025]['net_taxable_value']) if 2025 in h else None
    p['net_value_2016'] = '' if v16 is None else v16
    p['net_value_2025'] = '' if v25 is None else v25
    p['value_change_2016_2025'] = (v25 - v16) if (v16 is not None and v25 is not None) else ''
    sales = {}
    for y, r in h.items():
        d = r['deed_date_MMDDYY']
        if d and d >= '2016-01-01':
            sales[d] = (num(r['sale_price']) or 0, r['sale_sr1a_non_usable_code'])
    p['sales_2016_2025'] = '; '.join(f"{d} ${pr:,}" + (f" (non-usable code {c})" if c else '') for d, (pr, c) in sorted(sales.items()))
    ch = []
    ys = sorted(h)
    for a, b in zip(ys, ys[1:]):
        for k, label in (('property_class', 'class'), ('zoning', 'zone'), ('epl_own_name_of_owner', 'public owner')):
            va, vb = none_code(h[a][k].strip()), none_code(h[b][k].strip())
            if va != vb:
                ch.append(f"{b} {label} {va or '-'}→{vb or '-'}")
    p['tax_list_changes_2016_2025'] = '; '.join(ch)
    stats['with history'] += bool(h)
    stats['with 2016 and 2025'] += (v16 is not None and v25 is not None)
    stats['with a recorded deed 2016+'] += bool(sales)
    stats['class/zone/owner change'] += bool(ch)
with open('lots-with-activity.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows({k: p.get(k, '') for k in fields} for p in lots)
print('lot-history rows', len(out), 'lots', len(H), 'years', sorted({o['tax_year'] for o in out}))
print(dict(stats))
