"""Sokak + bina numarası -> konum. Kaynak: OpenStreetMap addr:* ve Overture işletme adresleri. kapi/*.json parçaları"""
import collections, json, math, os, re, shutil, statistics, sys, urllib.request as U
import duckdb
CEV = str.maketrans({'ı': 'i', 'İ': 'i', 'ş': 's', 'ğ': 'g', 'ü': 'u', 'ö': 'o', 'ç': 'c', 'â': 'a', '\u0307': None})
def fold(s): return re.sub(r'[^a-z0-9]+', ' ', s.replace('İ', 'i').replace('I', 'ı').lower().translate(CEV)).strip()
TUR = {'cd': 'cad', 'cad': 'cad', 'caddesi': 'cad', 'cadde': 'cad', 'sk': 'sok', 'sok': 'sok', 'sokak': 'sok', 'sokagi': 'sok', 'sokagı': 'sok', 'blv': 'bul', 'bul': 'bul', 'bulv': 'bul', 'bulvar': 'bul', 'bulvari': 'bul', 'yolu': 'yol', 'yol': 'yol'}
ATLA = {'no', 'numara', 'kat', 'daire', 'd', 'k', 'mah', 'mh', 'mahallesi', 'mahalle'}
def sokak(s):
    """'Bağdat Cd.' -> ('bagdat', 'cad')"""
    w = fold(s).split()
    for i in range(len(w) - 1, 0, -1):
        if w[i] in TUR: return ' '.join(w[:i]), TUR[w[i]]
    return None
def ayikla(a):
    """serbest adres -> (sokak anahtarı, no)"""
    for p in re.split(r'[,;|\n]', re.sub(r'(?i)\b(mah(?:allesi)?|mh)\b\.?', ',', a)):
        m = re.search(r'(.*?\b(?:cad(?:desi)?|cd|sokak|soka[ğg][ıi]|sok|sk|bulvar[ıi]?|bulv|blv|bul|yolu)\b\.?)\s*(?:üzeri)?\s*(?:d[ıi]ş kap[ıi])?\s*(?:no|numara)?\s*[:.]?\s*:?\s*(\d{1,4})\s*([a-zA-ZçÇ])?\b(?!\s*\.?\s*(?:kat|sok|sk|cad|cd))', p.strip(), re.I)
        if m:
            s = sokak(m[1])
            if s and 1 < len(s[0]) < 40 and int(m[2]): return s, int(m[2]), m[1].strip()
    m = re.search(r'(.*?\b(?:cad(?:desi)?|cd|sokak|soka[ğg][ıi]|sok|sk|bulvar[ıi]?|blv)\b\.?)\s*,?\s*no\s*[:.]?\s*(\d{1,4})', re.sub(r'(?i).*\b(mah(?:allesi)?|mh)\b\.?', '', a), re.I)
    if m:
        s = sokak(m[1].split(',')[-1])
        if s and 1 < len(s[0]) < 40 and int(m[2]): return s, int(m[2]), m[1].split(',')[-1].strip()
def main():
    N = []  # (anahtar, tür, no, y, x, ağırlık)
    for l in open(sys.argv[1], encoding='utf-8'):
        f = json.loads(l.lstrip('\x1e')); t = f['properties']; s = t.get('addr:street'); m = re.match(r'\s*(\d{1,4})', t.get('addr:housenumber', ''))
        if not s or not m or not int(m[1]): continue
        s = sokak(s); P = []
        def gez(c):
            if isinstance(c[0], (int, float)): P.append(c)
            else:
                for x in c: gez(x)
        gez(f['geometry']['coordinates'])
        if s: N.append((s, int(m[1]), sum(p[1] for p in P) / len(P), sum(p[0] for p in P) / len(P), 3))
    osm = len(N)
    R = sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', U.urlopen('https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/').read().decode()))
    c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    ham = c.execute(f"SELECT addresses[1].freeform, (bbox.ymin+bbox.ymax)/2, (bbox.xmin+bbox.xmax)/2, confidence FROM read_parquet('s3://overturemaps-us-west-2/release/{R[-1]}/theme=places/type=place/*') WHERE bbox.xmin BETWEEN 27.95 AND 29.96 AND bbox.ymin BETWEEN 40.79 AND 41.6 AND addresses[1].freeform IS NOT NULL").fetchall()
    for a, y, x, g in ham:
        r = ayikla(a)
        if r: N.append((r[0], r[1], y, x, 1))
    print('osm', osm, 'işletmeden', len(N) - osm, '/', len(ham))
    # sokak konumları: yanlış yere konmuş kaydı elemek için (aynı adlı gerçek sokağın yakınında olmalı)
    J = json.load(open('yerler2.json')); Y = json.load(open('yerler.json')); SK = collections.defaultdict(list)
    for a, i, k, y, x, *_ in J['y']:
        if k == 13:
            s = sokak(a)
            if s: SK[s].append((y / 1e4, x / 1e4, i, a))
    km = lambda a, b, c_, d: math.hypot((a - c_) * 111, (b - d) * 84)
    G = collections.defaultdict(list); disi = 0
    for s, n, y, x, w in N:
        L = SK.get(s) or SK.get((s[0], 'sok' if s[1] == 'cad' else 'cad'))
        if not L: disi += 1; continue
        e = min(L, key=lambda q: km(y, x, q[0], q[1]))
        if km(y, x, e[0], e[1]) > (3.5 if s[1] != 'sok' else 1.2): disi += 1; continue
        G[(e[3], e[2], round(e[0], 3), round(e[1], 3))].append((n, y, x, w))
    # aynı numara: OSM varsa o, yoksa ortanca; dağınıksa at
    out, top = [], 0
    for (ad, i, sy, sx), L in G.items():
        D = collections.defaultdict(list)
        for n, y, x, w in L: D[n].append((w, y, x))
        K = []
        for n, P in D.items():
            o = [p for p in P if p[0] == 3] or P; y, x = statistics.median(p[1] for p in o), statistics.median(p[2] for p in o)
            yak = [p for p in P if km(p[1], p[2], y, x) < .15]
            if len(o) >= 3 and len(yak) < len(P) / 2: continue
            K.append([n, y, x, sum(p[0] for p in yak)])
        # komşu numaralardan çok kopuk tek kayıtları at
        K.sort(); T = []
        for j, k in enumerate(K):
            kom = [q for q in K[max(0, j - 3):j + 4] if q is not k and abs(q[0] - k[0]) <= 40]
            if k[3] < 3 and len(kom) >= 2 and min(km(k[1], k[2], q[1], q[2]) - abs(q[0] - k[0]) * .012 for q in kom) > .25: continue
            T.append(k)
        if T: out.append([ad, i, [v for k in T for v in (k[0], round(k[1] * 1e5), round(k[2] * 1e5))]]); top += len(T)
    print('sokak', len(out), 'bina no', top, 'eşleşmeyen', disi)
    dizin = collections.defaultdict(list)
    for r in out: dizin[fold(r[0])[:2].ljust(2, '_').replace(' ', '_')].append(r)
    shutil.rmtree('kapi', ignore_errors=True); os.makedirs('kapi')
    for k, L in dizin.items(): json.dump(L, open(f'kapi/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'t': R[-1], 'i': J['ilce'], 'd': ' '.join(sorted(dizin))}, open('kapi/_.json', 'w'), ensure_ascii=False)
    B = [os.path.getsize('kapi/' + f) for f in os.listdir('kapi')]; print('dosya', len(B), 'KB', sum(B) // 1024, 'en büyük', max(B) // 1024)
    if top < 20000: sys.exit('az')
if __name__ == '__main__': main()
