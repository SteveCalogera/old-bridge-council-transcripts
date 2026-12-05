import csv,collections,json
P={r['pams_pin']:r for r in csv.DictReader(open('parcels.csv'))}
pm=list(csv.DictReader(open('permits.csv')))
ap=list(csv.DictReader(open('applications-by-lot.csv')))
rd=list(csv.DictReader(open('redevelopment.csv')))
def f(x):
    try: return float(x)
    except: return 0.0
L=collections.defaultdict(lambda: {'apps':set(),'permits':0,'cost':0.0,'new':0,'redev':set(),'pilot':set(),'block':'','lot':''})
for r in ap:
    if r['pams_pin']:
        d=L[r['pams_pin']]; d['apps'].add(r['application']); d['block'],d['lot']=r['block'],r['lot']
for r in pm:
    d=L[r['pams_pin']]; d['permits']+=1; d['cost']+=f(r['construction_cost']); d['new']+= r['permit_type']=='New'; d['block'],d['lot']=r['block'],r['lot']
for r in rd:
    if r['pams_pin']:
        d=L[r['pams_pin']]; d['block'],d['lot']=r['block'],r['lot']
        if r['area']: d['redev'].add(r['area'])
        if 'PILOT' in r['action']: d['pilot'].add(r['instrument'])
rows=[]
for pin,d in L.items():
    if not d['apps'] and not d['redev'] and not d['pilot']: continue  # only lots with board/council activity
    p=P.get(pin,{})
    rows.append({'pams_pin':pin,'block':d['block'],'lot':d['lot'],'on_current_parcel_list':'yes' if pin in P else '',
      'property_location':p.get('property_location',''),'property_class':p.get('property_class',''),'class_description':p.get('class_description',''),
      'net_assessed_value':p.get('net_assessed_value',''),'acres':p.get('acres',''),
      'board_applications':len(d['apps']),'application_numbers':' '.join(sorted(d['apps'])),
      'permits':d['permits'],'new_construction_permits':d['new'],'permit_construction_cost':int(d['cost']),
      'redevelopment_areas_named':'; '.join(sorted(d['redev'])),'pilot_or_financial_agreement':' '.join(sorted(d['pilot']))})
rows.sort(key=lambda r:(-r['board_applications'],-r['permit_construction_cost']))
with open('lots-with-activity.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('lots with activity',len(rows))
print('apps:',len({r['application'] for r in ap}),'P',len({r['application'] for r in ap if r['board']=='Planning'}),'Z',len({r['application'] for r in ap if r['board']=='Zoning'}))
print('app years', min(r['first_seen'] for r in ap if r['first_seen']), max(r['last_seen'] for r in ap))
print('permit years 2020+ share', sum(1 for r in pm if r['permit_date']>='2020')/len(pm))
print('match permits', collections.Counter(r['parcel_match'].split(' (')[0] for r in pm))
print('match apps', collections.Counter(r['parcel_match'].split(' (')[0] for r in ap))
print('redev rows',len(rd),'instruments',len({r['instrument'] for r in rd}),'lots',len({r['pams_pin'] for r in rd if r['pams_pin']}))
print('PILOT instruments', sorted({(r['instrument'],r['date'],r['area'],r['entity']) for r in rd if 'PILOT' in r['action']}))
print('parcels by class', collections.Counter(p['property_class'] for p in P.values()).most_common(8))
print('total net value', sum(f(p['net_assessed_value']) for p in P.values()))
top=sorted(pm,key=lambda r:-f(r['construction_cost']))[:10]
for r in top: print(r['construction_cost'],r['permit_date'],r['permit_no'],r['pams_pin'],r['use_group_description'][:35],r['record_id'],'apps',' '.join(sorted(L[r['pams_pin']]['apps'])),'|',' '.join(sorted(L[r['pams_pin']]['redev'])))
by_y=collections.defaultdict(float)
for r in pm: by_y[r['permit_date'][:4]]+=f(r['construction_cost'])
print({y:int(v) for y,v in sorted(by_y.items()) if y>='2020'})
