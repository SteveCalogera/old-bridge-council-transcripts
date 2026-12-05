"""Add columns from the Rutgers MOD-IV Historical Database (2025 tax list) to the land files.

Run from private/civic-web/land/ after build.py / lots.py:
    python3 -I scripts/add_rutgers.py raw/rutgers/modiv-old-bridge-2025.csv

Rutgers' export has no owner names (the field isn't offered), so owner_name stays blank.
It adds what the state's map layer lacks: the zoning district on the tax record and
whether the owner is a public body (township, county, state...).
"""
import csv, sys, collections

SRC = sys.argv[1]
R = {r['gis_pin']: r for r in csv.DictReader(open(SRC, encoding='utf-8', errors='replace'))}


def public_owner(r):
    v = r['epl_own_name_of_owner']
    return '' if v in ('No Code', '') else v


def zone(r):
    return r['zoning'].strip()


# parcels.csv
rows = list(csv.DictReader(open('parcels.csv')))
fields = [f for f in rows[0].keys() if f not in ('zoning_on_tax_record', 'public_owner_type', 'on_2025_tax_list')]
fields[fields.index('owner_name'):fields.index('owner_name')] = ['zoning_on_tax_record', 'public_owner_type', 'on_2025_tax_list']
hit = 0
for p in rows:
    r = R.get(p['pams_pin'])
    hit += bool(r)
    p['zoning_on_tax_record'] = zone(r) if r else ''
    p['public_owner_type'] = public_owner(r) if r else ''
    p['on_2025_tax_list'] = 'yes' if r else ''
with open('parcels.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows({k: p.get(k, '') for k in fields} for p in rows)
print('parcels', len(rows), 'on Rutgers 2025 list', hit)

# lots-with-activity.csv
rows = list(csv.DictReader(open('lots-with-activity.csv')))
fields = [f for f in rows[0].keys() if f not in ('zoning_on_tax_record', 'public_owner_type', 'on_2025_tax_list')]
i = fields.index('on_current_parcel_list') + 1
fields[i:i] = ['on_2025_tax_list']
j = fields.index('acres') + 1
fields[j:j] = ['zoning_on_tax_record', 'public_owner_type']
filled = collections.Counter()
for p in rows:
    r = R.get(p['pams_pin'])
    p['on_2025_tax_list'] = 'yes' if r else ''
    p['zoning_on_tax_record'] = zone(r) if r else ''
    p['public_owner_type'] = public_owner(r) if r else ''
    if r and not p['on_current_parcel_list']:
        # lot missing from the state's map layer but on the 2025 tax list: take its basics from there
        filled['basics filled from tax list'] += 1
        p['property_location'] = p['property_location'] or r['property_location']
        p['property_class'] = p['property_class'] or r['property_class']
        p['class_description'] = p['class_description'] or r['property_class_code_name']
        p['net_assessed_value'] = p['net_assessed_value'] or r['net_taxable_value']
        p['acres'] = p['acres'] or r['calculated_acreage']
with open('lots-with-activity.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows({k: p.get(k, '') for k in fields} for p in rows)
print('activity lots', len(rows), 'on 2025 list', sum(1 for p in rows if p['on_2025_tax_list']),
      'not on state layer', sum(1 for p in rows if not p['on_current_parcel_list']), dict(filled))
print('public owners among activity lots', collections.Counter(p['public_owner_type'] for p in rows if p['public_owner_type']))
print('activity lots by zone', collections.Counter(p['zoning_on_tax_record'] for p in rows).most_common(15))
