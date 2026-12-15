import csv,math,collections,re,json,sys
d=sys.argv[1]
gaz={r[0]:(float(r[5]),float(r[6].strip())) for r in csv.reader(open(d+'/2020_Gaz_zcta_national.txt'),delimiter='\t') if r[0]!='GEOID'}
cary=gaz['27511']
def mi(a,b):
    la1,lo1,la2,lo2=map(math.radians,(a[0],a[1],b[0],b[1]))
    h=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 3958.8*2*math.asin(math.sqrt(h))
# county centroid distance
cc={}
for r in csv.reader(open(d+'/2020_Gaz_counties_national.txt',encoding='latin-1'),delimiter='\t'):
    if r[0]=='NC': cc[r[3].replace(' County','')]=mi(cary,(float(r[8]),float(r[9].strip())))
# zip -> county (largest land part), and per-county min/max zip distance
best={}
for r in csv.reader(open(d+'/rel.txt',encoding='utf-8-sig'),delimiter='|'):
    if len(r)<17 or not r[1] or not r[9].startswith('37'):continue
    a=int(r[16] or 0)
    if r[1] not in best or a>best[r[1]][0]: best[r[1]]=(a,r[10].replace(' County',''))
zd=collections.defaultdict(list)
for z,(a,c) in best.items():
    if z in gaz: zd[c].append(mi(cary,gaz[z]))
z1=sorted([c for c in cc if min(zd[c])<=50],key=lambda c:cc[c])
z2=sorted([c for c in cc if max(zd[c])>50 and min(zd[c])<=200],key=lambda c:cc[c])
out=sorted([c for c in cc if min(zd[c])>200],key=lambda c:cc[c])
print('Z1',len(z1),z1); print('Z2',len(z2)); print('Out',len(out),out)
# OSHA candidates per county
rows=[r for r in csv.DictReader(open(d+'/ita.csv',encoding='utf-8',errors='replace')) if r['state'].strip().upper()=='NC']
def co(r):
    c=(r['company_name'] or r['establishment_name']).upper()
    c=re.sub(r'[^A-Z ]',' ',c); w=[x for x in c.split() if x not in ('THE','INC','LLC')]; return ' '.join(w[:2])
cnt=collections.Counter(co(r) for r in rows)
excl=('622','623','624','5613','813','4461','456110')
ups=re.compile(r'\bUPS\b|UNITED PARCEL|MARKEN|HARRIS TEETER|CVS|WALGREEN|WAL ?-?MART|SAM S CLUB|SAMS|PUBLIX|KROGER|COSTCO|TARGET',re.I)
mid=collections.Counter(); big=collections.Counter()
for r in rows:
    z=r['zip_code'].strip()[:5].zfill(5)
    if z not in gaz or z not in best: continue
    dist=mi(cary,gaz[z]); c=best[z][1]; e=int(float(r['annual_average_employees'] or 0))
    if r['naics_code'].startswith(excl) or ups.search(r['company_name']+' '+r['establishment_name']): continue
    if r['establishment_type'] not in ('1',''): continue  # government sites handled in municipal segment
    if r['naics_code'][:2] in ('44','45') and cnt[co(r)]>=3: continue
    if e>=250 and dist<=200: big[('Z1' if dist<=50 else 'Z2',c)]+=1
    elif dist<=50 and e>=20: mid[('Z1',c)]+=1
    elif 50<dist<=200 and e>=100: mid[('Z2',c)]+=1
json.dump({'z1':z1,'z2':z2,'cc':cc,'mid':{f'{k[0]}|{k[1]}':v for k,v in mid.items()},'big':{f'{k[0]}|{k[1]}':v for k,v in big.items()}},open(d+'/queue.json','w'))
print('mid Z1',sum(v for k,v in mid.items() if k[0]=='Z1'),'mid Z2',sum(v for k,v in mid.items() if k[0]=='Z2'),'big',sum(big.values()))
