"""Descarga productos y precios por tienda de SoloTodo (Chile) usando su API pública.
Uso: python3 solotodo_fetch.py <carpeta_salida>
Respeta pausas entre consultas para no sobrecargar el servicio."""
import json, os, sys, time, urllib.request, urllib.parse

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
API = 'https://publicapi.solotodo.com'
CATS = {3: 'cpu', 2: 'gpu', 5: 'mb', 7: 'ram', 39: 'ssd', 8: 'hdd', 9: 'psu', 10: 'case', 12: 'cool', 87: 'fan'}
UA = {'User-Agent': 'MiCompu Build/1.0 (proyecto personal de armado de PC)'}

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print('  reintento', i + 1, url[:90], e, flush=True); time.sleep(3 * (i + 1))
    raise RuntimeError('falló ' + url)

stores = get(f'{API}/stores/?countries=1')
json.dump(stores, open(os.path.join(OUT, 'stores.json'), 'w'), ensure_ascii=False)

ONLY = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None  # opcional: solo algunas categorías
for cid, name in CATS.items():
    if ONLY and name not in ONLY: continue
    products, page = [], 1
    while True:
        d = get(f'{API}/categories/{cid}/browse/?countries=1&page_size=200&page={page}')
        for r in d['results']:
            for pe in r['product_entries']:
                p = pe['product']; p.pop('description', None)
                products.append({'product': p, 'meta': pe['metadata']})
        if page * 200 >= d['count']: break
        page += 1; time.sleep(0.6)
    # precios por tienda, en lotes
    ids = [p['product']['id'] for p in products]
    ents = {}
    print(name, 'productos:', len(products), flush=True)
    for i in range(0, len(ids), 25):
        print('  lote', i, flush=True)
        q = '&'.join(f'ids={x}' for x in ids[i:i + 25])
        url = f'{API}/products/available_entities/?{q}&countries=1&page_size=100'
        while url:
            d = get(url)
            for r in d['results']:
                ents[r['product']['id']] = [
                    {k: e.get(k) for k in ('store', 'name', 'external_url', 'condition', 'sku', 'last_pricing_update')}
                    | {'normal_price': e['active_registry']['normal_price'], 'offer_price': e['active_registry']['offer_price'],
                       'available': e['active_registry']['is_available']}
                    for e in r['entities'] if e.get('active_registry')]
            url = d.get('next'); time.sleep(0.6)
    for p in products:
        p['entities'] = ents.get(p['product']['id'], [])
    json.dump(products, open(os.path.join(OUT, f'{name}.json'), 'w'), ensure_ascii=False)
    print(name, len(products), 'productos,', sum(len(p['entities']) for p in products), 'ofertas', flush=True)
