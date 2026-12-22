import re, urllib.request as U, duckdb
R = sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', U.urlopen('https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/').read().decode()))
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
c.execute(f"CREATE TABLE p AS SELECT names.primary ad, confidence g, basic_category k, bbox.xmin x, bbox.ymin y FROM read_parquet('s3://overturemaps-us-west-2/release/{R[-1]}/theme=places/type=place/*') WHERE bbox.xmin BETWEEN 27.95 AND 29.96 AND bbox.ymin BETWEEN 40.79 AND 41.6")
for q in ('%kapan%', 'mst%', '% mst %', '%smmm%', '%mali m%avir%'): print(q, c.execute("SELECT count(*) FROM p WHERE ad ILIKE ?", [q]).fetchone(), c.execute("SELECT ad, round(g,2), k FROM p WHERE ad ILIKE ? LIMIT 25", [q]).fetchall())
print('KONTROL', c.execute("SELECT ad, round(g,2) FROM p WHERE ad ILIKE '%u_ur kapan%' OR ad ILIKE '%mst m%hendis%' OR ad ILIKE '%kapan%m%avir%' OR ad ILIKE '% kapan'").fetchall())
