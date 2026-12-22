"""Karşıya test robotu: siteyi gerçek bir telefon kullanıcısı gibi açar, rastgele yolları dener.
Kullanım: python robot/robot.py [adres] [yol sayısı]. Hata bulursa rapor.md yazar ve 1 ile çıkar."""
import asyncio, datetime, json, random, re, sys
from playwright.async_api import async_playwright

ADRES = sys.argv[1] if len(sys.argv) > 1 else 'https://kapan-source.github.io/karsiya/'
SAYI = int(sys.argv[2]) if len(sys.argv) > 2 else 40
HATA, NOT = [], []
sayi = lambda s: int(re.sub(r'[^\d]', '', s) or -1)
KART = """()=>[...document.querySelectorAll('#res .card')].map(c=>({ad:c.querySelector('h3').textContent,tl:c.querySelectorAll('.nums b')[0].textContent,dk:c.querySelectorAll('.nums b')[1].textContent,kalem:[...c.querySelectorAll('.leg span')].map(x=>x.textContent),metin:c.textContent}))"""

async def yol_dene(g, a, b, saat, kalis, gd):
    ad = f'{a} → {b}, {saat}, {kalis} saat' + (', gidiş-dönüş' if gd else ', tek yön')
    await g.evaluate("()=>{document.querySelector('#ayr').open=true}")
    await g.fill('#from', a); await g.fill('#to', b); await g.fill('#when', saat)
    await g.set_checked('#round', gd); await g.select_option('#stay', kalis)
    await g.evaluate("document.querySelector('#res').innerHTML=''")
    await g.click('#go')
    try: await g.wait_for_selector('#res .card, #res [role=alert]', state='attached', timeout=30000)
    except Exception: HATA.append(f'{ad}: 30 saniyede sonuç gelmedi'); return
    await g.wait_for_function("()=>!document.querySelector('#go').disabled", timeout=30000)
    uyari = await g.query_selector('#res [role=alert]')
    if uyari:
        m = await uyari.inner_text()
        if 'aynı yer' not in m and 'çok yakın' not in m and 'Adalar’da' not in m: HATA.append(f'{ad}: {m}')
        return
    for k in await g.evaluate(KART):
        tl, dk = sayi(k['tl']), sayi(k['dk'])
        if re.search(r'NaN|undefined|null|Invalid|Infinity|\[object', k['metin']): HATA.append(f"{ad}: bozuk metin, {k['ad']}")
        if not 0 <= tl <= 6000: HATA.append(f"{ad}: tuhaf tutar {k['tl']}, {k['ad']}")
        if not 1 <= dk <= (480 if saat < '06:00' or saat > '22:30' else 300): HATA.append(f"{ad}: tuhaf süre {k['dk']} dk, {k['ad']}")
        top = sum(sayi(x.split('₺')[0]) for x in k['kalem'])
        if k['kalem'] and abs(top - tl) > 1: HATA.append(f"{ad}: kalemler {top} ₺, toplam {tl} ₺, {k['ad']}")

async def kos(g, sayac=SAYI):
    g.on('pageerror', lambda e: HATA.append('Sayfa hatası: ' + str(e)[:200]))
    await g.goto(ADRES, wait_until='domcontentloaded', timeout=60000)
    try: await g.wait_for_function("()=>/canlı|Canlı veri yok/.test(document.querySelector('#stat').innerText)", timeout=45000)
    except Exception: HATA.append('Açılış 45 saniyede tamamlanmadı')
    durum = (await g.inner_text('#stat')).replace('\n', ' ')
    canli = 'canlı' in durum
    if not canli: NOT.append('İBB verisi robota gelmedi (' + durum + '). GitHub sunucusu yurt dışında olduğu için tek başına hata sayılmaz.')
    if await g.evaluate('document.documentElement.scrollWidth>innerWidth+1'): HATA.append('Sayfa yana taşıyor')
    J = json.load(open('yerler.json', encoding='utf-8')); yer = [y[0] for y in J['y'] if y[2] < 10 and J['ilce'][y[1]] not in ('Şile', 'Silivri', 'Çatalca')] + ['Taksim', 'Kadıköy', 'Beylikdüzü', 'Kartal', 'Sarıyer', 'Üsküdar', 'Bakırköy', 'Pendik'] * 60
    if len(yer) < 100: HATA.append(f'Yer listesi eksik: {len(yer)}')
    await g.fill('#to', ''); await g.click('#to'); await g.keyboard.type('itü ayazağa', delay=50); await g.wait_for_timeout(6000)
    if 'Kampüs' not in await g.inner_text('#ont'): HATA.append('Yer önerisi çıkmıyor: itü ayazağa')
    await g.fill('#to', ''); await g.keyboard.type('media markt', delay=50); await g.wait_for_timeout(5000)
    if await g.locator('#ont li[data-i]').count() < 3: HATA.append('İşletme önerisi çıkmıyor: media markt')
    await g.fill('#to', ''); await g.keyboard.type('bağdat caddesi 120', delay=50); await g.wait_for_timeout(5000)
    if 'Caddesi 120' not in await g.inner_text('#ont'): HATA.append('Bina numarası önerisi çıkmıyor')
    r = random.Random(datetime.datetime.now().strftime('%Y%m%d%H'))
    for i in range(sayac):
        a, b = r.sample(yer, 2); s = r.choice([r.randrange(6, 23)] * 5 + [r.randrange(0, 6)])
        await yol_dene(g, a, b, f'{s:02d}:{r.randrange(60):02d}', r.choice(['1', '2', '4', '8', '10', '24']), r.random() < .75)
    # yanlış yazım, aynı yer
    await yol_dene(g, 'uskudar', 'KADIKÖY', '10:00', '2', True)
    # haritada gör, sonuca dön
    await g.locator('.best summary').first.click(); await g.locator('.best [data-m]').first.click(); await g.wait_for_timeout(1500)
    if not await g.locator('#map path.leaflet-interactive').count() and not await g.locator('#map canvas').count(): HATA.append('Yol haritada çizilmedi')
    await g.click('#don'); await g.wait_for_timeout(300)
    if await g.locator('#map').is_visible(): HATA.append('Sonuca dönünce harita kapanmadı')
    await g.fill('#from', 'olmayan bir yer'); await g.click('#go'); await g.wait_for_selector('#res [role=alert]', timeout=15000)
    # otoparklar ve ayrıntı
    await g.click('[data-t=park]'); await g.wait_for_timeout(800)
    for metin in ('fatih', 'kadikoy', ''):
        await g.fill('#q', metin); await g.wait_for_timeout(500)
        if not await g.locator('#list .p').count(): HATA.append(f'Otopark araması boş: "{metin}"')
    if canli:
        n = await g.locator('#list .p').count()
        for i in r.sample(range(min(n, 40)), 5):
            await g.locator('#list .p').nth(i).click(); await g.wait_for_selector('#bk', timeout=10000); await g.wait_for_timeout(1200)
            t = await g.inner_text('#det')
            if re.search('NaN|undefined', t): HATA.append('Bozuk otopark ayrıntısı: ' + t[:80])
            await g.click('#bk'); await g.wait_for_timeout(300)
    # seferler: her hat
    await g.click('[data-t=sefer]')
    for h in await g.evaluate("[...document.querySelectorAll('#sl option')].map(o=>o.value)"):
        await g.select_option('#sl', h); t = await g.inner_text('#sr')
        if len(t) < 10 or re.search('NaN|undefined|Invalid', t): HATA.append(f'Seferler bozuk: {h}')
    await g.click('[data-t=ayar]')
    if not await g.locator('#ca').count(): await g.click('#arac [data-git=ara]')
    await g.fill('#ca', 'bmw')
    if await g.locator('#cl button').count() < 15: HATA.append('Araba araması çalışmıyor')
    return durum

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        c = await b.new_context(viewport={'width': 390, 'height': 800}, locale='tr-TR', timezone_id='Europe/Istanbul', is_mobile=True, has_touch=True)
        g = await c.new_page()
        await c.route('**/*tile.openstreetmap*/**', lambda r: r.abort())  # harita sunucusunu yormayalım
        durum = '?'
        try: durum = await kos(g)
        except Exception as e: HATA.append('Robot takıldı: ' + str(e)[:300])
        await b.close()
    zaman = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).strftime('%d.%m.%Y %H:%M')
    s = [f'**{zaman}**, {SAYI} rastgele yol denendi. Durum: {durum}', '']
    s += [f'### {len(HATA)} sorun bulundu'] + ['- ' + h for h in dict.fromkeys(HATA)] if HATA else ['Sorun bulunmadı.']
    s += ['', *NOT]
    open('rapor.md', 'w').write('\n'.join(s)); print('\n'.join(s))
    sys.exit(bool(HATA))

if __name__ == '__main__': asyncio.run(main())
