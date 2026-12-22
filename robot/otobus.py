"""İETT hatlarını, duraklarını ve planlanan kalkış saatlerini iett.istanbul'dan toplar -> otobus.json
Kullanım: python robot/otobus.py [en çok hat] [en çok yeni durak]. Nazik çalışır; bilinen durak konumu tekrar sorulmaz."""
import concurrent.futures as C, gzip, html, json, os, re, sys, threading, time, urllib.parse as Q, urllib.request as U
SITE = 'https://iett.istanbul'
UA = 'Karsiya/1.0 (+https://github.com/kapan-source/karsiya)'
HAT = int(sys.argv[1]) if len(sys.argv) > 1 else 9999
DUR = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
CIKTI = 'otobus.json'
kilit, son, hata = threading.Lock(), [0.0], []

def al(yol, veri=None, post=False, url=SITE, bekle=40):
    for k in range(3):
        with kilit:  # saniyede en çok ~5 istek
            d = son[0] + .2 - time.time()
            if d > 0: time.sleep(d)
            son[0] = time.time()
        try:
            u, b = url + yol, None
            if veri: b, u = (Q.urlencode(veri).encode(), u) if post else (None, u + '?' + Q.urlencode(veri))
            r = U.urlopen(U.Request(u, data=b, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip', 'X-Requested-With': 'XMLHttpRequest'}), timeout=bekle)
            x = r.read(); return (gzip.decompress(x) if r.headers.get('Content-Encoding') == 'gzip' else x).decode('utf-8', 'replace')
        except Exception as e:
            if k == 2: hata.append(f'{yol} {veri and dict(list(veri.items())[:1])}: {e}'); return ''
            time.sleep(3 * (k + 1))

def duz(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

def hatlar():
    H = {}
    for a in ['A', 'E', 'I', 'İ', 'O', 'U', 'Ü'] + list('0123456789'):
        try: L = json.loads(al('/tr/RouteStation/GetSearchItems', {'key': a, 'langid': 1}) or '{}').get('list') or []
        except ValueError: L = []
        for e in L:
            if not e.get('Stationcode') and re.fullmatch(r'[0-9A-ZÇĞİÖŞÜ\-/. ]{1,14}', e.get('Code') or ''): H[e['Code'].strip()] = duz(e['Name'])
    return H

def dk(t):
    m = re.fullmatch(r'(\d{1,2}):(\d\d)', t); return int(m[1]) * 60 + int(m[2]) if m else None

def saatler(h):
    out = []
    for t in re.findall(r'<table[^>]*line-table.*?</table>', h, re.S):
        bas = duz((re.search(r'<th[^>]*>(.*?)</th>', t, re.S) or [0, ''])[1]); G = [[], [], []]
        for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', re.split(r'<tbody', t, maxsplit=1)[-1], re.S):
            td = [duz(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
            if len(td) == 3:
                for i, x in enumerate(td):
                    m = re.search(r'\d{1,2}:\d\d', x)
                    if m: G[i].append(dk(m[0]))
        out.append([re.sub(r'\s*KALKIŞ$', '', bas), G])
    return out

def hat(kod):
    s = al('/RouteDetail', {'hkod': kod}); g = lambda i: html.unescape((re.search(r'<input[^>]*id="%s"[^>]*>' % i, s) or [''])[0])
    v = lambda i: (re.search(r'value="([^"]*)"', g(i)) or [0, ''])[1]
    d = al('/tr/RouteStation/GetStationForRoute', {'hatkod': kod, 'hatstart': v('hatstart'), 'hatend': v('hatend'), 'langid': 1})
    Y = []
    for k in re.split(r'line-pass-header', d)[1:]:
        Y.append([(m[0], duz(re.sub(r'<span>.*?</span>', '', m[1])), duz((re.search(r'<span>(.*?)</span>', m[1], re.S) or [0, ''])[1])) for m in re.findall(r'dkod=(\d+)[^>]*>(.*?)</a>', k, re.S)])
    t = al('/tr/RouteStation/GetScheduledDepartureTimes', {'rstart': v('SHATBASI'), 'rend': v('SHATSONU'), 'timeschule': v('GetPlanlananSeferSaati'), 'freq': v('GetMetobusFrekans'), 'lngid': 1, 'hCode': kod}, True)
    return kod, Y, saatler(t)

def konum(k):
    s = al('/StationDetail', {'dkod': k}); m = [re.search(r'value="([\d.]+)"\s+id="%s"' % i, s) for i in ('slat', 'slng')]
    if all(m):
        a, b = float(m[0][1]), float(m[1][1])
        if 40.5 < a < 41.7 and 27.8 < b < 30.2: return k, [round(a, 5), round(b, 5)]
    return k, None

def main():
    try: E = json.load(open(CIKTI))
    except (OSError, ValueError): E = {'durak': {}, 'hat': {}}
    H = hatlar(); print('hat listesi', len(H)); K = sorted(H)[:HAT] if HAT > 50 else ['16D', '129T', '500T', '14B', '28T', '15F', 'E-3', '34', '76D', '20K', 'KM34', '11P'][:HAT]
    D, R = {}, {}
    with C.ThreadPoolExecutor(4) as ex:
        for kod, Y, T in ex.map(hat, K):
            if not any(len(y) > 1 for y in Y):
                if kod in E['hat']: R[kod] = E['hat'][kod]
                continue
            for y in Y:
                for c, n, i in y: D[c] = [re.sub(r'^\d+\.\s*', '', n), i.lstrip('- ')]
            R[kod] = {'n': H.get(kod, kod), 'y': [[int(c) for c, _, _ in y] for y in Y], 's': [g for _, g in T], 'k': [a for a, _ in T]}
        P = {k: v[2:] for k, v in E['durak'].items() if len(v) == 4}
        eksik = [k for k in D if k not in P][:DUR]; print('durak', len(D), 'konumu sorulacak', len(eksik))
        for k, p in ex.map(konum, eksik):
            if p: P[k] = p
    for h in R.values():
        for y in h['y']:
            for c in y:
                c = str(c)
                if c not in D and c in E['durak']: D[c] = E['durak'][c][:2]
    if len(R) < .8 * len(E['hat']): sys.exit('Hat sayısı çok düştü, eski veri korunuyor')
    out = {'t': time.strftime('%Y-%m-%d'), 'kaynak': 'iett.istanbul', 'durak': {k: v + P[k] for k, v in sorted(D.items()) if k in P}, 'hat': R}
    json.dump(out, open(CIKTI, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('yazıldı: hat', len(R), 'saatli', sum(any(g for y in h['s'] for g in y) for h in R.values()), 'konumlu durak', len(out['durak']), '/', len(D), 'boyut', os.path.getsize(CIKTI), 'hata', len(hata)); print(*hata[:8], sep='\n')

if __name__ == '__main__': main()
