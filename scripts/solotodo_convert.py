"""Convierte la descarga de SoloTodo (Chile) al formato de datos de MiCompu Build.
Precios en CLP. Uso: python3 solotodo_convert.py <raw> <salida> <fecha>"""
import json, os, re, sys

RAW, OUT, DATE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
L = lambda f: json.load(open(os.path.join(RAW, f + '.json')))
STORES = {s['id']: s['name'] for s in L('stores')}
SOCKS = {'AM4': 'AM4', 'AM5': 'AM5', 'LGA 1700': 'LGA1700', 'LGA 1851': 'LGA1851'}

def offers(item):
    o = [e for e in item['entities'] if e.get('available') and (e.get('condition') or '').endswith('NewCondition')
         and float(e['offer_price']) > 1000]
    o.sort(key=lambda e: float(e['offer_price']))
    seen, out = set(), []
    for e in o:
        if e['store'] in seen: continue
        seen.add(e['store'])
        out.append([STORES.get(e['store'], f"Tienda {e['store']}"), int(float(e['offer_price'])), int(float(e['normal_price'])), e['external_url']])
    return out

def clean(n):
    return re.sub(r'\s*\[[^\]]*\]\s*$', '', n).strip()

def base(item, extra):
    of = offers(item)
    if not of: return None
    d = dict(n=clean(item['product']['name']), p=of[0][1], pn=min(x[2] for x in of), of=of[:10], ns=len(of),
             sid=item['product']['id'])
    d.update(extra); return d

def write(cat, items, prefix):
    items = [x for x in items if x]
    items.sort(key=lambda x: x['p'])
    for i, x in enumerate(items): x['id'] = f'{prefix}{i}'
    with open(os.path.join(OUT, cat + '.json'), 'w') as f:
        f.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in items) + '\n]\n')
    print(cat, len(items), 'con', sum(x['ns'] for x in items), 'ofertas')
    return items

# ---------------- CPU ----------------
ARCH = {'Zen 2': 0.80, 'Zen 3': 0.92, 'Zen 4': 1.02, 'Zen 5': 1.08, 'Alder Lake': 0.97, 'Raptor Lake': 1.0,
        'Arrow Lake': 0.95, 'Arrow Lake Refresh': 0.97}
MEM = {'AM4': ['DDR4'], 'AM5': ['DDR5'], 'LGA1700': ['DDR4', 'DDR5'], 'LGA1851': ['DDR5']}
cpus = []
for it in L('cpu'):
    s = it['product']['specs']; sock = SOCKS.get(s.get('socket_socket_name'))
    a = s.get('core_architecture_name')
    if not sock or a not in ARCH: continue
    n = clean(it['product']['name']); amd = 'AMD' in n
    boost = (s.get('max_turbo_frequency') or s.get('frequency') or 4000) / 1000
    c = s.get('total_core_count') or s.get('core_count_value') or 6; ec = s.get('e_core_count_value') or 0
    x3d = 'X3D' in n; apu = bool(re.search(r'\d{4}G\b|\d{4}GT\b', n))
    g = ARCH[a] * boost
    if x3d: g *= (1.18 if a == 'Zen 3' else 1.2) * (0.93 if c > 8 else 1)
    if apu: g *= 0.88
    g *= 0.55 if c <= 2 else 0.82 if c <= 4 else (0.95 if c <= 6 else 1.0)
    pc = c - ec
    mtf = ARCH[a] * boost * ((pc * (1.25 if not a.startswith('Arrow') else 1.12)) + ec * 0.55) * (0.9 if c > 8 else 1)
    tdp = s.get('tdp') or 65
    if amd: w = round(tdp * 1.35)
    else: w = 253 if (tdp >= 125 and c >= 20) else 181 if tdp >= 125 else (180 if c >= 16 else 117 if tdp >= 65 else 90)
    gfx = (s.get('graphics_name') or 'No posee') != 'No posee'
    cpus.append(base(it, dict(b='AMD' if amd else 'Intel', sock=sock, c=c, arch=a, boost=boost, tdp=tdp, w=w, g=g,
                              mtf=mtf, pm=s.get('passmark_score') or 0, igpu=(2 if re.search(r'8[67]00G', n) else 1) if gfx else 0,
                              cool=int((s.get('cooler_name') or 'No posee') != 'No posee'), mem=MEM[sock])))
cpus = [x for x in cpus if x]
gref = max([x['g'] for x in cpus if '9800X3D' in x['n']] or [max(x['g'] for x in cpus)])
# indice multihilo: PassMark cuando existe, si no la estimacion calibrada contra PassMark
pairs = [(x['mtf'], x['pm']) for x in cpus if x['pm']]
k = sorted(p / m for m, p in pairs)[len(pairs) // 2]  # mediana
for x in cpus:  # descarta PassMark incoherentes (datos mal cargados)
    if x['pm'] and not (0.5 < x['pm'] / (x['mtf'] * k) < 2): x['pm'] = 0
for x in cpus:
    x['g'] = round(x['g'] / gref * 100, 1)
    x['mtsrc'] = 'PassMark' if x['pm'] else 'estimado'
    x['mt_raw'] = x['pm'] or x['mtf'] * k
mref = max(x['mt_raw'] for x in cpus)
for x in cpus:
    x['mt'] = round(x['mt_raw'] / mref * 100, 1)
    for kk in ('mtf', 'mt_raw'): x.pop(kk)
write('cpu', cpus, 'c')

# ---------------- GPU ----------------
GAME = {'GeForce RTX 5090': 125, 'GeForce RTX 5080': 86, 'GeForce RTX 5070 Ti': 76, 'GeForce RTX 5070': 62, 'GeForce RTX 5060 Ti': 45,
        'GeForce RTX 5060': 38, 'GeForce RTX 5050': 27, 'GeForce RTX 3080 Ti': 52, 'GeForce RTX 3080': 47, 'GeForce RTX 3070 Ti': 41,
        'GeForce RTX 3070': 38, 'GeForce RTX 3060 Ti': 34, 'GeForce RTX 3060': 25, 'GeForce RTX 3050': 15, 'GeForce RTX 2080 Super': 31,
        'GeForce RTX 2080': 29.5, 'GeForce RTX 2070 Super': 27, 'GeForce RTX 2060': 19, 'GeForce GTX 1660 Super': 15.5, 'GeForce GTX 1660 Ti': 15.5,
        'GeForce GTX 1650 Super': 12, 'GeForce GTX 1080': 19.5, 'Radeon RX 9070 XT': 74, 'Radeon RX 9070': 65, 'Radeon RX 9060 XT': 43,
        'Radeon RX 7600': 29, 'Radeon RX 6900 XT': 54, 'Radeon RX 6800 XT': 52, 'Radeon RX 6700 XT': 32, 'Radeon RX 6650 XT': 28,
        'Radeon RX 6600 XT': 27, 'Radeon RX 5700 XT': 25, 'Radeon RX 5600 XT': 21, 'Arc B580': 34, 'Arc B570': 29, 'Arc A580': 21, 'Arc A380': 9}
gpus = []
for it in L('gpu'):
    s = it['product']['specs']; fam = s.get('gpu_line_family_name') or ''
    if fam not in ('GeForce', 'Radeon', 'Arc') or 'Pro' in (s.get('gpu_name') or ''): continue
    chip = f"{fam} {s['gpu_name']}"
    ts = s.get('gpu_tdmark_time_spy_score') or 0
    sc = GAME.get(chip) or (round(ts / 360, 1) if ts else None)
    if not sc: continue
    vram = round((s.get('memory_quantity_value') or 8192) / 1024)
    if chip in ('GeForce RTX 5060 Ti', 'Radeon RX 9060 XT') and vram <= 8: sc *= 0.97
    gpus.append(base(it, dict(b='NVIDIA' if fam == 'GeForce' else 'Intel' if fam == 'Arc' else 'AMD', chip=chip, s=round(sc, 1),
                              ts=ts, vram=vram, w=int(s.get('gpu_tdp') or 200), len=int(s.get('length') or 0), psu=None, lanes=int(s.get('bus_bus_lane_value') or 16))))
write('gpu', gpus, 'g')

# ---------------- Placas ----------------
FF = {'ATX': 'ATX', 'Micro ATX': 'mATX', 'Mini ITX': 'ITX', 'Extended ATX': 'EATX', 'E-ATX': 'EATX'}
mbs = []
for it in L('mb'):
    s = it['product']['specs']; sock = SOCKS.get(s.get('chipset_northbridge_family_socket_socket_name'))
    ff = FF.get(s.get('format_format_name'))
    if not sock or not ff: continue
    ch = s.get('chipset_name') or ''
    maxw = 125 if ch[:1] in ('A', 'H') else 300 if ch[:1] in ('X', 'Z') else 230
    mbs.append(base(it, dict(sock=sock, ch=ch, ff=ff, mem=s.get('memory_slots_mtype_itype_type_name'), slots=s.get('memory_slots_quantity') or 2,
                             maxmem=None, maxw=maxw)))
mbs = [m for m in mbs if m and m['mem'] in ('DDR4', 'DDR5')]
write('mb', mbs, 'm')

# ---------------- RAM ----------------
rams = []
for it in L('ram'):
    s = it['product']['specs']
    t = s.get('bus_bus_bus_type_name')
    if t not in ('DDR4', 'DDR5') or s.get('bus_bus_bus_format_name') != 'DIMM' or s.get('is_ecc') or s.get('is_fully_buffered'): continue
    if 'Server' in str(s.get('tags')) or 'servidor' in str(s.get('warnings')).lower(): continue
    st = s.get('capacity_dimm_quantity_value') or 1; cap = round((s.get('capacity_total_capacity_value') or 0) / 1024)
    if cap < 8: continue
    sp = s.get('bus_frequency_value') or 0
    r = base(it, dict(type=t, cap=cap, st=st, sp=sp, cl=s.get('latency_cl_value')))
    if r:
        r['n'] = re.sub(r'\s*\(\d+ x \d+ ?GB \| [^)]*\)', '', r['n']) + f" ({st}x{cap // st}GB {t}-{sp})"; rams.append(r)
write('ram', rams, 'r')

# ---------------- Almacenamiento ----------------
stos = []
for it in L('ssd'):
    s = it['product']['specs']; bus = s.get('ssd_type_bus_bus_with_version_bus_name'); fam = s.get('ssd_type_format_family_name')
    kind = 'NVMe' if bus == 'PCIe' and fam == 'M.2' else 'SATA' if bus == 'SATA' else None
    if not kind: continue
    ver = s.get('ssd_type_bus_bus_with_version_version') or '0'
    stos.append(base(it, dict(kind=kind, cap=s.get('capacity_value') or 0, iface=f"{fam} {bus} {ver if kind == 'NVMe' else ''}".strip(),
                              pcie=int(float(ver)) if kind == 'NVMe' and re.match(r'^[\d.]+$', ver) else 0, dram=s.get('has_dram_name'))))
for it in L('hdd'):
    s = it['product']['specs']
    if s.get('size_value') != 3.5 or s.get('type_name') != 'HDD': continue
    stos.append(base(it, dict(kind='HDD', cap=s.get('capacity_value') or 0, iface=f"SATA · {s.get('rpm_value')} RPM", pcie=0)))
write('sto', [x for x in stos if x and x['cap'] >= 240], 's')

# ---------------- Fuentes ----------------
EFF = {'80PLUS': 'White', '80PLUS Bronze': 'Bronze', '80PLUS Silver': 'Silver', '80PLUS Gold': 'Gold', '80PLUS Platinum': 'Platinum', '80PLUS Titanium': 'Titanium'}
psus = []
for it in L('psu'):
    s = it['product']['specs']; w = s.get('power_value') or 0
    if w < 300: continue
    psus.append(base(it, dict(w=w, ff='SFX' if s.get('size_name') == 'SFX' else 'ATX', eff=EFF.get(s.get('certification_name'), 'Sin certificación'),
                              mod='Sí' if s.get('is_modular') else 'No')))
write('psu', psus, 'p')

# ---------------- Gabinetes ----------------
CFF = {'Extended ATX': ['EATX', 'ATX', 'mATX', 'ITX'], 'ATX': ['ATX', 'mATX', 'ITX'], 'Micro ATX': ['mATX', 'ITX'], 'Mini ITX': ['ITX']}
def slots_len(lst):
    best = 0
    for y in lst or []:
        m = re.match(r'(\d+)\s*x\s*(\d+)\s*mm', y.get('unicode', ''))
        if m and int(m.group(2)) in (120, 140): best = max(best, int(m.group(1)) * int(m.group(2)))
    return min(best, 420)
def case_fans(s):
    # ranuras para ventiladores por posición: {'f': [[3,120],[2,140]], ...}; 'inc' = ventiladores incluidos [cantidad, mm]
    fs = {}
    for key, pos in (('frontal_fan_slots', 'f'), ('top_fan_slots', 't'), ('rear_fan_slots', 'r'), ('bottom_fan_slots', 'b'), ('side_fan_slots', 's')):
        v = [[y.get('quantity') or 1, y.get('fan_mm')] for y in s.get(key) or [] if y.get('fan_mm') in (80, 92, 120, 140, 200)]
        if v: fs[pos] = v
    inc = [[y.get('quantity') or 1, y.get('fan_mm')] for y in s.get('included_fans') or [] if y.get('fan_mm')]
    return dict(fs=fs, inc=inc, incn=s.get('included_fan_count') or sum(q for q, _ in inc))
cases = []
for it in L('case'):
    s = it['product']['specs']; fmt = s.get('largest_motherboard_format_format_name')
    if fmt not in CFF: continue
    gl, ch = s.get('max_video_card_length') or 0, s.get('max_cpu_cooler_height') or 0
    rad = max(slots_len(s.get('frontal_fan_slots')), slots_len(s.get('top_fan_slots')))
    rad = {280: 280, 360: 360, 420: 420, 240: 240, 120: 120, 140: 140}.get(rad, 360 if rad > 360 else 240 if rad > 240 else rad)
    est = []
    if not gl: gl = {'Extended ATX': 400, 'ATX': 360, 'Micro ATX': 330, 'Mini ITX': 320}[fmt]; est.append('gpu')
    if not ch: ch = {'Extended ATX': 175, 'ATX': 165, 'Micro ATX': 160, 'Mini ITX': 140}[fmt]; est.append('cool')
    if not s.get('frontal_fan_slots') and not s.get('top_fan_slots'): rad = 240; est.append('rad')
    cases.append(base(it, dict(type={'Extended ATX': 'E-ATX', 'ATX': 'ATX', 'Micro ATX': 'Micro-ATX', 'Mini ITX': 'Mini-ITX'}[fmt],
                               ff=CFF[fmt], gpu=gl, coolH=ch, rad=rad, psu=['SFX'] if fmt == 'Mini ITX' else ['ATX', 'SFX'],
                               est=est + (['psu'] if fmt == 'Mini ITX' else []), vol=None, **case_fans(s))))
write('case', cases, 'k')

# ---------------- Ventiladores de gabinete ----------------
fans = []
if os.path.exists(os.path.join(RAW, 'fan.json')):
    for it in L('fan'):
        s = it['product']['specs']; sz = s.get('size_value')
        if sz not in (80, 92, 120, 140, 200): continue
        il = (s.get('illumination_name') or 'No')
        rgb = 'No' if il == 'No' else 'ARGB' if 'ARGB' in il.upper() else 'RGB' if il in ('RGB', 'Multicolor') else 'LED ' + il.lower()
        con = [c['name'] for c in s.get('power_connectors') or []]
        fans.append(base(it, dict(sz=sz, pk=s.get('included_fan_count_value') or 1, rpm=s.get('rpm') or None,
            cfm=s.get('airflow') or None, sp=s.get('static_pressure') or None, db=s.get('noise_level') or None,
            rgb=rgb, pwm=any('4' in c for c in con), con=con, hub=bool(s.get('includes_hub')),
            bear=s.get('bearing_name') or None)))
write('fan', fans, 'v')

# ---------------- Disipadores ----------------
BIG = r'NH-D15|Peerless Assassin|Phantom Spirit|Dark Rock Pro|Dark Rock Elite|AK620|Frost Commander|Royal Knight|Royal Pretor|Freezer 36|Freezer 50|Dual Tower|Doble torre|FC140|Mugen'
cools = []
for it in L('cool'):
    s = it['product']['specs']; n = clean(it['product']['name'])
    socks = sorted({SOCKS[y['socket_name']] for g in s.get('grouped_sockets') or [] for y in g.get('sockets', []) if y.get('socket_name') in SOCKS})
    if not socks: continue
    if s.get('type_name') == 'Refrigeración líquida':
        m = re.search(r'\b(120|240|280|360|420)\b', n)
        rad = int(m.group(1)) if m else 240
        cools.append(base(it, dict(kind='aio', rad=rad, h=0, tdp={120: 160, 240: 230, 280: 260, 360: 300, 420: 330}[rad], sock=socks)))
    else:
        h = s.get('height') or 0; price = min((float(e['offer_price']) for e in it['entities']), default=0)
        if h and h < 80: tdp = 95
        elif re.search(BIG, n, re.I): tdp = 250
        else: tdp = 130 if price < 20000 else 160 if price < 32000 else 200
        cools.append(base(it, dict(kind='air', rad=0, h=h or 155, hest=not h, tdp=tdp, sock=socks)))
write('cool', cools, 'h')

json.dump(dict(built=DATE, currency='CLP', sources=[
    {'n': 'SoloTodo (precios y especificaciones de tiendas chilenas)', 'u': 'https://www.solotodo.cl'}],
    stores=len({s[0] for f in ('cpu', 'gpu', 'mb', 'ram', 'sto', 'psu', 'case', 'cool', 'fan') if os.path.exists(os.path.join(OUT, f + '.json')) for x in json.load(open(os.path.join(OUT, f + '.json'))) for s in x['of']})),
    open(os.path.join(OUT, 'meta.json'), 'w'), ensure_ascii=False)
print(json.load(open(os.path.join(OUT, 'meta.json'))))
