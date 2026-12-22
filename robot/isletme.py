"""İstanbul'daki işletmeler (Overture Maps Places, © Overture Maps Foundation) -> isletme/*.json parçaları.
Her işletme, adındaki ayırt edici kelimelerin baş harflerine göre küçük dosyalara dağıtılır; telefon yalnızca gerekeni indirir."""
import collections, json, os, re, shutil, sys, urllib.request as U
import duckdb
KOK = 'https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/'
IL = 'https://nominatim.openstreetmap.org/lookup?osm_ids=R223474&format=geojson&polygon_geojson=1&polygon_threshold=0.001'
UA = {'User-Agent': 'Karsiya/1.0 (+https://github.com/kapan-source/karsiya)'}
PARCA, GENEL = 1200, 2500  # dosya başına kayıt; bundan sık geçen kelime ayırt edici sayılmaz
AT = {'atm', 'geographic_entities', 'lake', 'bridge', 'recreational_trail_or_path', 'historic_site', 'beach', 'public_plaza', 'airport', 'public_transit_facility_or_service', 'park', 'parking', 'military_site', 'mountain', 'river', 'island', 'forest'}
KAT = {'restaurant': 'Restoran', 'casual_eatery': 'Restoran', 'fast_food_restaurant': 'Fast food', 'cafe': 'Kafe', 'coffee_shop': 'Kafe', 'bar': 'Bar', 'lounge': 'Bar', 'dance_club': 'Gece kulübü', 'non_alcoholic_beverage_venue': 'Kafe', 'food_and_drink': 'Yeme içme', 'food_and_beverage_store': 'Market / gıda', 'convenience_store': 'Market', 'superstore': 'Market', 'warehouse_club_store': 'Market', 'farmers_market': 'Pazar', 'fashion_and_apparel_store': 'Giyim', 'hardware_home_and_garden_store': 'Ev / yapı market', 'electronics_store': 'Elektronik', 'flowers_and_gifts_store': 'Çiçek / hediye', 'arts_crafts_and_hobby_store': 'Hobi', 'second_hand_store': 'İkinci el', 'personal_care_and_beauty_store': 'Kozmetik', 'books_music_and_video_store': 'Kitap / müzik', 'sporting_goods_store': 'Spor mağazası', 'department_store': 'Mağaza', 'shopping': 'Mağaza', 'specialty_store': 'Mağaza', 'toys_and_games_store': 'Oyuncak', 'office_supply_store': 'Kırtasiye', 'animal_and_pet_store': 'Petshop', 'animal_or_pet_service': 'Veteriner / pet', 'pharmacy_and_drug_store': 'Eczane', 'shopping_mall': 'AVM / çarşı', 'real_estate_service': 'Emlak', 'housing_or_property_service': 'Emlak', 'personal_or_beauty_service': 'Kuaför / güzellik', 'wellness_service': 'Spa / sağlıklı yaşam', 'event_or_party_service': 'Organizasyon', 'event_venue': 'Etkinlik mekânı', 'automotive_service': 'Oto servis', 'vehicle_service': 'Oto servis', 'vehicle_parts_store': 'Oto yedek parça', 'auto_dealer': 'Oto galeri', 'vehicle_dealer': 'Oto galeri', 'rental_service': 'Kiralama', 'gas_station': 'Benzinlik', 'fueling_station': 'Benzinlik / şarj', 'manufacturer': 'Üretici', 'supplier_or_distributor': 'Toptancı', 'wholesaler': 'Toptancı', 'b2b_service': 'Şirket', 'b2b_industrial_and_machine_service': 'Sanayi', 'b2b_transportation_and_storage_service': 'Lojistik', 'shipping_or_delivery_service': 'Kargo', 'storage_facility': 'Depo', 'b2b_office_and_professional_service': 'Şirket', 'b2b_science_and_technology_service': 'Şirket', 'b2b_energy_and_utility_service': 'Şirket', 'professional_service': 'Şirket', 'corporate_or_business_office': 'Şirket', 'technical_service': 'Teknik servis', 'home_service': 'Ev hizmeti', 'laundry_service': 'Kuru temizleme', 'building_or_construction_service': 'İnşaat', 'design_service': 'Tasarım', 'printing_service': 'Matbaa', 'media_service': 'Medya', 'financial_service': 'Finans / sigorta', 'bank_or_credit_union': 'Banka', 'attorney_or_law_firm': 'Hukuk bürosu', 'legal_service': 'Hukuk bürosu', 'travel_service': 'Seyahat acentesi', 'travel_and_transportation': 'Ulaşım', 'taxi_or_ride_share_service': 'Taksi', 'hotel': 'Otel', 'lodging': 'Konaklama', 'campground': 'Kamp', 'hospital': 'Hastane', 'surgery': 'Klinik', 'dental_clinic': 'Diş kliniği', 'diagnostics_imaging_or_lab_service': 'Muayenehane / klinik', 'outpatient_care_facility': 'Klinik', 'behavioral_or_mental_health_clinic': 'Klinik', 'health_care': 'Sağlık', 'medical_service': 'Sağlık', 'specialized_health_care': 'Sağlık', 'physical_medicine_and_rehabilitation': 'Fizik tedavi', 'vision_or_eye_care_clinic': 'Göz kliniği', 'reproductive_perinatal_and_womens_care': 'Klinik', 'complementary_and_alternative_medicine': 'Sağlık', 'senior_living_facility': 'Huzurevi', 'gym': 'Spor salonu', 'fitness_studio': 'Spor salonu', 'sport_or_fitness_facility': 'Spor tesisi', 'sport_or_recreation_club': 'Spor kulübü', 'sport_league': 'Spor kulübü', 'sports_and_recreation': 'Spor tesisi', 'sport_field': 'Saha', 'sport_court': 'Saha', 'stadium_arena': 'Stadyum / salon', 'swimming_pool': 'Havuz', 'elementary_school': 'Okul', 'middle_school': 'Okul', 'high_school': 'Okul', 'preschool': 'Anaokulu', 'specialty_school': 'Kurs', 'education': 'Eğitim', 'educational_service': 'Eğitim', 'place_of_learning': 'Eğitim', 'college_university': 'Üniversite', 'campus_building': 'Üniversite', 'library': 'Kütüphane', 'museum': 'Müze', 'art_gallery': 'Galeri', 'theatre_venue': 'Tiyatro', 'movie_theater': 'Sinema', 'music_venue': 'Konser mekânı', 'arts_and_entertainment': 'Eğlence', 'arcade': 'Oyun salonu', 'amusement_park': 'Lunapark', 'cultural_center': 'Kültür merkezi', 'community_center': 'Kültür merkezi', 'muslim_place_of_worship': 'Cami', 'christian_place_of_worship': 'Kilise', 'religious_organization': 'Dernek / vakıf', 'civic_organization': 'Dernek / vakıf', 'social_or_community_service': 'Dernek / vakıf', 'community_and_government': 'Kamu', 'government_office': 'Kamu', 'police_station': 'Polis', 'political_organization': 'Parti', 'condominium': 'Site', 'farm': 'Çiftlik'}
CEV = str.maketrans({'ı': 'i', 'İ': 'i', 'ş': 's', 'ğ': 'g', 'ü': 'u', 'ö': 'o', 'ç': 'c', 'â': 'a', '\u0307': None})
# kişisel yer adları
EV = {'ev', 'evim', 'evimiz', 'bizim ev', 'home', 'my home', 'sweet home', 'home sweet home', 'evim evim guzel evim', 'evim guzel evim', 'canim evim', 'yuvam', 'yatagim', 'odam', 'balkon', 'balkonum', 'is yeri', 'isyerim', 'is', 'ofis', 'ofisim', 'okul', 'okulum'}
def fold(s): return re.sub(r'[^a-z0-9]+', ' ', s.replace('İ', 'i').replace('I', 'ı').lower().translate(CEV)).strip()
def main():
    R = sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', U.urlopen(KOK, timeout=60).read().decode())); print('sürüm', R[-1])
    il = json.dumps(json.load(U.urlopen(U.Request(IL, headers=UA), timeout=90))['features'][0]['geometry'])
    c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
    c.execute(f"""CREATE TABLE p AS SELECT names.primary ad, basic_category k, confidence g, (bbox.xmin+bbox.xmax)/2 x, (bbox.ymin+bbox.ymax)/2 y, operating_status d
      FROM read_parquet('s3://overturemaps-us-west-2/release/{R[-1]}/theme=places/type=place/*', hive_partitioning=1)
      WHERE bbox.xmin BETWEEN 27.95 AND 29.96 AND bbox.ymin BETWEEN 40.79 AND 41.6 AND confidence>=0.5""")
    P = c.execute("SELECT ad,k,g,x,y FROM p WHERE ST_Contains(ST_GeomFromGeoJSON(?), ST_Point(x,y)) AND coalesce(d,'open')<>'permanently_closed' ORDER BY g DESC", [il]).fetchall(); print('ham', len(P))
    kova = collections.defaultdict(list)
    for a, ilce, y, x in json.load(open('otobus.json'))['durak'].values(): kova[int(y * 50), int(x * 50)].append((y, x, ilce.replace('ADALAR', 'Adalar')))
    def ilce(y, x):
        for r in range(6):
            L = [d for i in range(-r, r + 1) for j in range(-r, r + 1) for d in kova.get((int(y * 50) + i, int(x * 50) + j), ())]
            if L: return min(L, key=lambda d: (d[0] - y) ** 2 + ((d[1] - x) * .76) ** 2)[2]
        return ''
    I, K, Y, gor = [], [], [], collections.defaultdict(list)
    def no(L, v):
        if v not in L: L.append(v)
        return L.index(v)
    for ad, k, g, x, y in P:
        if k in AT or not ad: continue
        ad = re.sub(r'\s*[-/|(]*\s*(?:\+?90|0)?\s*\(?[25]\d{2}\)?[\s-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}\)?', ' ', ad)  # ada yazılmış telefon
        ad = re.sub(r'\s+', ' ', re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d™®]', '', ad)).strip(' -|/,.'); f = fold(ad)
        if not 2 < len(ad) <= 70 or len(f) < 2 or len(f) < .5 * len(ad) or f.isdigit() or f in EV: continue
        if any(abs(y - a) < .0014 and abs(x - b) < .0018 for a, b in gor[f]): continue
        gor[f].append((y, x)); Y.append((ad, no(I, ilce(y, x)), no(K, KAT.get(k, 'İşletme')), round(y * 1e4), round(x * 1e4), f.split()))
    say = collections.Counter(w for r in Y for w in set(r[5])); genel = {w for w, n in say.items() if n > GENEL or len(w) == 1}
    print('işletme', len(Y), 'genel kelimeler', sorted(genel, key=lambda w: -say[w])); print(collections.Counter(K[r[2]] for r in Y).most_common(25))
    dizin = collections.defaultdict(list)
    for n, r in enumerate(Y):
        for w in ({w for w in r[5] if w not in genel} or {max(r[5], key=len)}): dizin[w].append(n)
    shutil.rmtree('isletme', ignore_errors=True); os.makedirs('isletme'); D = []
    def yaz(ad, S):
        S = sorted(S)[:6000]; D.append(ad)
        json.dump([list(Y[n][:5]) for n in S], open(f'isletme/{ad}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    def bol(on, W):
        S = {n for w in W for n in dizin[w]}
        if len(S) <= PARCA and len(on) > 1: return yaz(on, S)
        if on in W: yaz(on + '_', dizin[on])
        alt = collections.defaultdict(list)
        for w in W:
            if w != on: alt[w[:len(on) + 1]].append(w)
        for a, w in sorted(alt.items()): bol(a, w)
    bol('', list(dizin))
    json.dump({'t': R[-1], 'kaynak': '© Overture Maps Foundation', 'i': I, 'k': K, 'g': sorted(genel), 'd': ' '.join(D)}, open('isletme/_.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    B = [os.path.getsize('isletme/' + f) for f in os.listdir('isletme')]; print('dosya', len(B), 'toplam MB', round(sum(B) / 1e6, 1), 'en büyük KB', max(B) // 1024, 'dizin KB', os.path.getsize('isletme/_.json') // 1024)
    if len(Y) < 150000: sys.exit('işletme sayısı beklenenden az')
main()
