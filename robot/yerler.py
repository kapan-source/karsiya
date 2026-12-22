"""İstanbul'daki adlı yerleri OpenStreetMap'ten toplar -> yerler.json  (© OpenStreetMap katkıcıları, ODbL)"""
import collections, json, math, os, re, sys, time, urllib.parse as Q, urllib.request as U
UA = {'User-Agent': 'Karsiya/1.0 (+https://github.com/kapan-source/karsiya)'}
SUNUCU = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
ALAN = 'area["ISO3166-2"="TR-34"]->.a;'
def sor(q):
    for k in range(9):
        try:
            r = U.urlopen(U.Request(SUNUCU[k % 3], data=Q.urlencode({'data': '[out:json][timeout:280][maxsize:900000000];' + ALAN + q}).encode(), headers=UA), timeout=300)
            j = json.load(r)
            if j.get('elements') and 'error' not in str(j.get('remark', '')): return j['elements']
            print('boş', j.get('remark'))
        except Exception as e: print('deneme', k, e)
        time.sleep(20 + 10 * k)
    sys.exit('Overpass yanıt vermedi')
# kategori: (etiket, izin verilen değerler (None = hepsi), sıra puanı, görünen ad)
KAT = ['Mahalle', 'Üniversite', 'Hastane', 'AVM', 'İskele / terminal', 'Gezilecek yer', 'Stadyum / salon', 'Okul', 'Park', 'Kültür', 'Otel', 'Kamu', 'Cami / ibadet', 'Cadde / sokak', 'Yeme içme', 'Dükkân', 'Site / bina', 'Yer']
def kat(t):
    a, s, o, l = t.get('amenity'), t.get('shop'), t.get('tourism'), t.get('leisure')
    if t.get('place') in ('suburb', 'quarter', 'neighbourhood', 'town', 'village', 'island', 'islet', 'square', 'locality', 'hamlet', 'city_block'): return 0
    if a in ('university', 'college') or t.get('building') == 'university': return 1
    if a in ('hospital', 'clinic') or t.get('healthcare') in ('hospital', 'clinic'): return 2
    if s in ('mall', 'department_store'): return 3
    if a in ('ferry_terminal', 'bus_station') or t.get('aeroway') in ('aerodrome', 'terminal') : return 4
    if o in ('museum', 'attraction', 'viewpoint', 'zoo', 'aquarium', 'theme_park', 'gallery', 'artwork') or t.get('historic'): return 5
    if l in ('stadium', 'sports_centre', 'sports_hall', 'fitness_centre', 'marina', 'swimming_pool'): return 6
    if a in ('school', 'kindergarten', 'language_school', 'prep_school', 'driving_school', 'music_school'): return 7
    if l in ('park', 'garden', 'nature_reserve', 'beach_resort', 'playground') or t.get('natural') in ('beach', 'wood', 'cape', 'bay') or t.get('landuse') in ('cemetery', 'forest', 'recreation_ground'): return 8
    if a in ('theatre', 'cinema', 'library', 'arts_centre', 'conference_centre', 'events_venue', 'community_centre', 'exhibition_centre', 'nightclub', 'studio', 'social_centre'): return 9
    if o in ('hotel', 'hostel', 'guest_house', 'apartment', 'motel'): return 10
    if a in ('townhall', 'courthouse', 'police', 'post_office', 'fire_station', 'public_building', 'embassy', 'marketplace') or t.get('office') in ('government', 'diplomatic', 'ngo', 'association') or t.get('diplomatic'): return 11
    if a in ('place_of_worship', 'monastery'): return 12
    if t.get('highway') in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'pedestrian', 'service', 'steps', 'footway'): return 13
    if a in ('restaurant', 'cafe', 'fast_food', 'bar', 'pub', 'ice_cream', 'food_court', 'biergarten'): return 14
    if s or t.get('craft') or a in ('pharmacy', 'bank', 'car_wash', 'fuel', 'doctors', 'dentist', 'veterinary'): return 15
    if t.get('building') or t.get('landuse') in ('residential', 'commercial', 'industrial', 'retail', 'education', 'institutional', 'military', 'construction') or t.get('office') or t.get('man_made'): return 16
    if a in ('parking', 'atm', 'bench', 'toilets', 'waste_basket', 'taxi', 'parking_entrance', 'parking_space', 'charging_station', 'vending_machine', 'drinking_water', 'fountain', 'recycling', 'telephone', 'shelter', 'bicycle_rental'): return None
    return 17 if a or l or o or t.get('healthcare') else None
def kucuk(s): return s.replace('İ', 'i').replace('I', 'ı').lower()
def main():
    otob = json.load(open('otobus.json'))['durak']; kova = collections.defaultdict(list)
    for a, ilce, y, x in otob.values(): kova[int(y * 50), int(x * 50)].append((y, x, ilce))
    def ilce(y, x):
        for r in range(0, 6):
            L = [d for i in range(-r, r + 1) for j in range(-r, r + 1) for d in kova.get((int(y * 50) + i, int(x * 50) + j), ())]
            if L: return min(L, key=lambda d: (d[0] - y) ** 2 + ((d[1] - x) * .76) ** 2)[2]
        return ''
    E = []
    for q in ['nwr["name"]["amenity"](area.a);out center tags;', 'nwr["name"]["shop"](area.a);out center tags;',
              '(nwr["name"]["tourism"](area.a);nwr["name"]["leisure"](area.a);nwr["name"]["historic"](area.a);nwr["name"]["healthcare"](area.a);nwr["name"]["office"](area.a);nwr["name"]["aeroway"](area.a););out center tags;',
              '(nwr["name"]["place"](area.a);nwr["name"]["landuse"](area.a);nwr["name"]["natural"](area.a);nwr["name"]["building"](area.a);nwr["name"]["man_made"](area.a);relation["name"]["boundary"="administrative"]["admin_level"="8"](area.a););out center tags;',
              'way["name"]["highway"](area.a);out center tags;']:
        e = sor(q); print(len(e), q[:60]); E += e; time.sleep(10)
    gor, Y = set(), []
    for e in E:
        t = e['tags']; id_ = (e['type'], e['id'])
        if id_ in gor: continue
        gor.add(id_); c = e.get('center') or e; ad = re.sub(r'\s+', ' ', t['name']).strip()
        k = 0 if t.get('boundary') == 'administrative' else kat(t)
        if k is None or 'lat' not in c or not 2 < len(ad) < 90 or not re.search(r'[^\W\d_]{2}', ad): continue
        es = [t[x] for x in ('short_name', 'alt_name', 'official_name', 'name:tr', 'old_name', 'loc_name') if t.get(x) and kucuk(t[x]) != kucuk(ad)]
        Y.append([ad, k, c['lat'], c['lon'], ' '.join(dict.fromkeys(es))[:90]])
    # aynı ad + kategori birbirine yakınsa tek kayıt; sokaklar daha geniş birleşir
    Y.sort(key=lambda y: (y[1], y[0])); S, son = [], collections.defaultdict(list)
    for y in Y:
        m = kucuk(y[0]); r = 2.0 if y[1] == 13 else .35
        if any(math.hypot((y[2] - a) * 111, (y[3] - b) * 84) < (r if k == y[1] else .35) for a, b, k in son[m]): continue
        son[m].append((y[2], y[3], y[1])); S.append(y)
    I = []; 
    def no(i):
        if i not in I: I.append(i)
        return I.index(i)
    out = {'t': time.strftime('%Y-%m-%d'), 'kaynak': '© OpenStreetMap katkıcıları (ODbL)', 'kat': KAT, 'ilce': I,
           'y': [[a, no(ilce(y, x)), k, round(y * 1e4), round(x * 1e4)] + ([es] if es else []) for a, k, y, x, es in S]}
    try: eski = len(json.load(open('yerler.json'))['y'])
    except (OSError, ValueError): eski = 0
    if len(S) < .7 * eski: sys.exit('Yer sayısı çok düştü, eski liste korunuyor')
    json.dump(out, open('yerler.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('yer', len(S), collections.Counter(KAT[y[1]] for y in S).most_common(), 'boyut', os.path.getsize('yerler.json'))
    for a in ('ayazağa', 'cevahir', 'zorlu'): print([y[:2] + [y[4]] for y in S if a in kucuk(y[0])][:8])
main()
