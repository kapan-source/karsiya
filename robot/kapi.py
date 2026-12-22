import collections, json, re, sys, urllib.request as U
import duckdb
n = 0; sok = collections.Counter(); ilk = []; yok = 0; ilce = collections.Counter()
for l in open(sys.argv[1], encoding='utf-8'):
    f = json.loads(l.lstrip('\x1e')); t = f['properties']
    if not t.get('addr:housenumber'): continue
    n += 1; s = t.get('addr:street') or t.get('addr:place')
    if not s: yok += 1
    sok[s] += 1; ilce[t.get('addr:district') or t.get('addr:city')] += 1
    if len(ilk) < 12 or n % 20000 == 0: ilk.append((s, t['addr:housenumber'], t.get('addr:neighbourhood')))
print('OSM kapı', n, 'sokaksız', yok, 'farklı sokak', len(sok), ilce.most_common(12), ilk[:25])
R = sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', U.urlopen('https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/').read().decode()))
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
W = "bbox.xmin BETWEEN 27.95 AND 29.96 AND bbox.ymin BETWEEN 40.79 AND 41.6"
P = f"read_parquet('s3://overturemaps-us-west-2/release/{R[-1]}/theme=%s/*', hive_partitioning=1)"
try: print('Overture adres', c.execute(f"SELECT count(*) FROM {P % 'addresses/type=address'} WHERE {W}").fetchall(), c.execute(f"SELECT country,number,street FROM {P % 'addresses/type=address'} WHERE {W} LIMIT 5").fetchall())
except Exception as e: print('adres yok', e)
print('işletme adresi', c.execute(f"SELECT count(*), count(*) FILTER (regexp_matches(addresses[1].freeform,'[0-9]')) FROM {P % 'places/type=place'} WHERE {W}").fetchall(), c.execute(f"SELECT names.primary, addresses[1].freeform FROM {P % 'places/type=place'} WHERE {W} AND addresses[1].freeform IS NOT NULL LIMIT 400").fetchall()[::10])
