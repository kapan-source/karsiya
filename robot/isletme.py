"""İstanbul'daki işletmeler (Overture Maps Places) -> isletme/*.json parçaları"""
import collections, json, re, subprocess, sys, urllib.request as U
import duckdb
KOK = 'https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/'
def main():
    R = sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', U.urlopen(KOK, timeout=60).read().decode())); print('sürümler', R)
    c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    yol = f"read_parquet('s3://overturemaps-us-west-2/release/{R[-1]}/theme=places/type=place/*', hive_partitioning=1)"
    kol = [r[0] for r in c.execute(f"DESCRIBE SELECT * FROM {yol}").fetchall()]; print('sütunlar', kol)
    c.execute(f"CREATE TABLE p AS SELECT * FROM {yol} WHERE bbox.xmin BETWEEN 27.95 AND 29.96 AND bbox.ymin BETWEEN 40.79 AND 41.6")
    for q in ("SELECT count(*), count(*) FILTER (confidence>0.5), count(*) FILTER (confidence>0.7), count(*) FILTER (confidence>0.9) FROM p",
              "SELECT addresses[1].region, count(*) FROM p GROUP BY 1 ORDER BY 2 DESC LIMIT 12",
              "SELECT s.dataset, count(*) FROM (SELECT unnest(sources) s FROM p) GROUP BY 1 ORDER BY 2 DESC LIMIT 8",
              "SELECT round(confidence,1), list(names.primary)[1:10] FROM p GROUP BY 1 ORDER BY 1") + (("SELECT operating_status, count(*) FROM p GROUP BY 1",) if 'operating_status' in kol else ()):
        try: [print(r) for r in c.execute(q).fetchall()]
        except Exception as e: print('HATA', q[:60], e)
    for k in ('categories.primary', 'basic_category', 'taxonomy.primary'):
        try: print(k, c.execute(f"SELECT {k}, count(*) n FROM p GROUP BY 1 ORDER BY n DESC LIMIT 150").fetchall())
        except Exception as e: print(k, 'yok', str(e)[:80])
main()
