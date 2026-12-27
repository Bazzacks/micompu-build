"""Arma data/old.json: procesadores, tarjetas de video y placas madre que ya no se venden
(catálogo histórico completo de SoloTodo), para reconocer equipos antiguos.
Uso: python3 solotodo_legacy.py <carpeta_con_*_all.json> <salida/old.json>
Los *_all.json se descargan con fetch_all.py (endpoint /products/?categories=...).
La página descarta las piezas que hoy sí están a la venta (mismo id de SoloTodo o mismo chip y VRAM)."""
import json, os, re, sys
RAW, OUT = sys.argv[1], sys.argv[2]
L = lambda f: json.load(open(os.path.join(RAW, f + '_all.json')))
clean = lambda n: re.sub(r'\s*\[[^\]]*\]\s*$', '', n).strip()

# zócalo SoloTodo -> nombre usado en MiCompu Build, y memoria que admite
SOCK = {'AM5': 'AM5', 'AM4': 'AM4', 'AM3+': 'AM3+', 'AM3': 'AM3', 'AM2+': 'AM2+', 'AM2': 'AM2', 'FM2+': 'FM2+', 'FM2': 'FM2', 'FM1': 'FM1',
        'LGA 1851': 'LGA1851', 'LGA 1700': 'LGA1700', 'LGA 1200': 'LGA1200', 'LGA 1151 (8va / 9na gen)': 'LGA1151v2',
        'LGA 1151 (6ta / 7ma gen)': 'LGA1151', 'LGA 1150': 'LGA1150', 'LGA 1155': 'LGA1155', 'LGA 1156': 'LGA1156',
        'LGA 2066': 'LGA2066', 'LGA 2011-v3': 'LGA2011-3', 'LGA 2011': 'LGA2011', 'LGA 1366': 'LGA1366', 'LGA 775': 'LGA775'}
MEM = {'AM5': ['DDR5'], 'AM4': ['DDR4'], 'AM3+': ['DDR3'], 'AM3': ['DDR3'], 'AM2+': ['DDR2'], 'AM2': ['DDR2'], 'FM2+': ['DDR3'], 'FM2': ['DDR3'],
       'FM1': ['DDR3'], 'LGA1851': ['DDR5'], 'LGA1700': ['DDR4', 'DDR5'], 'LGA1200': ['DDR4'], 'LGA1151v2': ['DDR4'], 'LGA1151': ['DDR4', 'DDR3'],
       'LGA1150': ['DDR3'], 'LGA1155': ['DDR3'], 'LGA1156': ['DDR3'], 'LGA2066': ['DDR4'], 'LGA2011-3': ['DDR4'], 'LGA2011': ['DDR3'],
       'LGA1366': ['DDR3'], 'LGA775': ['DDR2', 'DDR3']}
# rendimiento por núcleo relativo (Raptor Lake = 1); los 4 primeros son los mismos de solotodo_convert.py
ARCH = {'Zen 2': 0.80, 'Zen 3': 0.92, 'Zen 4': 1.02, 'Zen 5': 1.08, 'Alder Lake': 0.97, 'Raptor Lake': 1.0, 'Arrow Lake': 0.95,
        'Arrow Lake Refresh': 0.97, 'Zen+': 0.66, 'Zen': 0.62, 'Excavator': 0.45, 'Steamroller': 0.42, 'Piledriver': 0.40,
        'Bulldozer': 0.36, 'K10': 0.40, 'Llano': 0.38, 'Rocket Lake': 0.82, 'Comet Lake': 0.74, 'Coffee Lake': 0.73, 'Kaby Lake': 0.72,
        'Skylake': 0.71, 'Cascade Lake': 0.70, 'Broadwell': 0.67, 'Haswell': 0.66, 'Ivy Bridge': 0.61, 'Sandy Bridge': 0.58,
        'Westmere': 0.52, 'Nehalem': 0.50, 'Penryn': 0.40, 'Core': 0.34}

cpus = []
for it in L('cpu'):
    s = it['specs']; sock = SOCK.get(s.get('socket_socket_name')); a = s.get('core_architecture_name')
    if not sock or a not in ARCH: continue
    n = clean(it['name']); amd = 'AMD' in n or (s.get('line_family_brand_brand_name') == 'AMD')
    boost = (s.get('max_turbo_frequency') or s.get('frequency') or 3000) / 1000
    c = s.get('total_core_count') or s.get('core_count_value') or 4; ec = s.get('e_core_count_value') or 0
    x3d = 'X3D' in n; apu = bool(re.search(r'\d{4}G\b|\d{4}GE\b', n)) and a.startswith('Zen')
    g = ARCH[a] * boost
    if x3d: g *= (1.18 if a == 'Zen 3' else 1.2) * (0.93 if c > 8 else 1)
    if apu: g *= 0.88
    if a in ('Bulldozer', 'Piledriver', 'Steamroller', 'Excavator'): c_eff = c * 0.75  # módulos compartidos
    else: c_eff = c
    g *= 0.55 if c_eff <= 2 else 0.82 if c_eff <= 4 else (0.95 if c_eff <= 6 else 1.0)
    thr = s.get('thread_count_value') or c
    mtf = ARCH[a] * boost * (((c - ec) * (1.25 if thr > c else 1.0)) + ec * 0.55) * (0.9 if c > 8 else 1)
    tdp = s.get('tdp') or 65
    w = round(tdp * 1.35) if amd else (253 if (tdp >= 125 and c >= 20) else 181 if (tdp >= 125 and sock in ('LGA1700', 'LGA1851')) else round(tdp * 1.15))
    gfx = (s.get('graphics_name') or 'No posee') != 'No posee'
    cpus.append(dict(n=n, sid=it['id'], b='AMD' if amd else 'Intel', sock=sock, c=c, arch=a, boost=boost, tdp=tdp, w=w, g=g, mtf=mtf,
                     pm=s.get('passmark_score') or 0, igpu=(2 if re.search(r'8[67]00G', n) else 1) if gfx else 0,
                     cool=int((s.get('cooler_name') or 'No posee') != 'No posee'), mem=MEM[sock]))
gref = max(x['g'] for x in cpus if '9800X3D' in x['n'])
pairs = sorted(x['pm'] / x['mtf'] for x in cpus if x['pm'])
k = pairs[len(pairs) // 2]
for x in cpus:
    if x['pm'] and not (0.5 < x['pm'] / (x['mtf'] * k) < 2): x['pm'] = 0
    x['g'] = round(x['g'] / gref * 100, 1); x['mtsrc'] = 'PassMark' if x['pm'] else 'estimado'; x['mt_raw'] = x['pm'] or x['mtf'] * k
mref = max(x['mt_raw'] for x in cpus if x['sock'] in ('AM5', 'LGA1700', 'LGA1851'))
for x in cpus:
    x['mt'] = round(x['mt_raw'] / mref * 100, 1)
    for kk in ('mtf', 'mt_raw'): x.pop(kk)

# ---- tarjetas de video: una entrada por chip + VRAM ----
GAME = {'GeForce RTX 5090': 125, 'GeForce RTX 5080': 86, 'GeForce RTX 5070 Ti': 76, 'GeForce RTX 5070': 62, 'GeForce RTX 5060 Ti': 45,
        'GeForce RTX 5060': 38, 'GeForce RTX 5050': 27, 'GeForce RTX 3080 Ti': 52, 'GeForce RTX 3080': 47, 'GeForce RTX 3070 Ti': 41,
        'GeForce RTX 3070': 38, 'GeForce RTX 3060 Ti': 34, 'GeForce RTX 3060': 25, 'GeForce RTX 3050': 15, 'GeForce RTX 2080 Super': 31,
        'GeForce RTX 2080': 29.5, 'GeForce RTX 2070 Super': 27, 'GeForce RTX 2060': 19, 'GeForce GTX 1660 Super': 15.5, 'GeForce GTX 1660 Ti': 15.5,
        'GeForce GTX 1650 Super': 12, 'GeForce GTX 1080': 19.5, 'Radeon RX 9070 XT': 74, 'Radeon RX 9070': 65, 'Radeon RX 9060 XT': 43,
        'Radeon RX 7600': 29, 'Radeon RX 6900 XT': 54, 'Radeon RX 6800 XT': 52, 'Radeon RX 6700 XT': 32, 'Radeon RX 6650 XT': 28,
        'Radeon RX 6600 XT': 27, 'Radeon RX 5700 XT': 25, 'Radeon RX 5600 XT': 21, 'Arc B580': 34, 'Arc B570': 29, 'Arc A580': 21, 'Arc A380': 9}
raw = []
for it in L('gpu'):
    s = it['specs']; fam = s.get('gpu_line_family_name') or ''
    if fam not in ('GeForce', 'Radeon', 'Arc') or not s.get('gpu_name') or 'Pro' in s['gpu_name']: continue
    raw.append((it, s, f"{fam} {s['gpu_name']}", s.get('gpu_tdmark_time_spy_score') or 0, s.get('gpu_tdmark_fire_strike_score') or 0))
rat = sorted(ts / fs for _, _, _, ts, fs in raw if ts and fs); r_tf = rat[len(rat) // 2]  # Time Spy ≈ Fire Strike × r_tf
groups = {}
for it, s, chip, ts, fs in raw:
    vram = max(1, round((s.get('memory_quantity_value') or 1024) / 1024)) if (s.get('memory_quantity_value') or 0) >= 900 else round((s.get('memory_quantity_value') or 1024) / 1024, 1)
    groups.setdefault((chip, vram), []).append((it, s, ts or (fs * r_tf if fs else 0)))
gpus = []
for (chip, vram), L2 in groups.items():
    tss = sorted(t for _, _, t in L2 if t)
    ts = tss[len(tss) // 2] if tss else 0
    sc = GAME.get(chip) or (round(ts / 360, 1) if ts else None)
    if not sc: continue
    it, s, _ = L2[0]; fam = chip.split()[0]
    gpus.append(dict(n=chip if re.search(r'\d+ ?GB', chip) else f'{chip} {vram:g} GB', sid=it['id'], sids=[x[0]['id'] for x in L2], b='NVIDIA' if fam == 'GeForce' else 'Intel' if fam == 'Arc' else 'AMD',
                     chip=chip, s=max(0.3, round(sc, 1)), ts=round(ts), tsest=not any(x[2] and x[1].get('gpu_tdmark_time_spy_score') for x in L2),
                     vram=vram, w=int(s.get('gpu_tdp') or 150), len=0, psu=None, lanes=int(s.get('bus_bus_lane_value') or 16)))

# ---- placas madre ----
FF = {'ATX': 'ATX', 'Micro ATX': 'mATX', 'Mini ITX': 'ITX', 'Extended ATX': 'EATX', 'E-ATX': 'EATX'}
mbs = []
for it in L('mb'):
    s = it['specs']; sock = SOCK.get(s.get('chipset_northbridge_family_socket_socket_name')); ff = FF.get(s.get('format_format_name'))
    mem = s.get('memory_slots_mtype_itype_type_name')
    if not sock or not ff or mem not in ('DDR2', 'DDR3', 'DDR4', 'DDR5'): continue
    ch = s.get('chipset_name') or ''
    maxw = 125 if ch[:1] in ('A', 'H') else 300 if ch[:1] in ('X', 'Z') else 230
    mbs.append(dict(n=clean(it['name']), sid=it['id'], sock=sock, ch=ch, ff=ff, mem=mem, slots=s.get('memory_slots_quantity') or 2, maxmem=None, maxw=maxw))

# ---- RAM, almacenamiento, fuentes, gabinetes, disipadores y ventiladores (archivos aparte, se cargan solo si se piden) ----
def has(f): return os.path.exists(os.path.join(RAW, f + '_all.json'))
extra = {}
if has('ram'):
    rams = []
    for it in L('ram'):
        sp_ = it['specs']; t = sp_.get('bus_bus_bus_type_name')
        if t not in ('DDR2', 'DDR3', 'DDR4', 'DDR5') or sp_.get('bus_bus_bus_format_name') != 'DIMM' or sp_.get('is_ecc') or sp_.get('is_fully_buffered'): continue
        st = sp_.get('capacity_dimm_quantity_value') or 1; capm = sp_.get('capacity_total_capacity_value') or 0
        cap = round(capm / 1024) if capm >= 1024 else round(capm / 1024, 1)
        if not cap: continue
        spd = sp_.get('bus_frequency_value') or 0
        n = re.sub(r'\s*\(\d+ x \d+ ?GB \| [^)]*\)', '', clean(it['name'])) + f" ({st}x{cap / st:g}GB {t}-{spd})"
        rams.append(dict(n=n, sid=it['id'], type=t, cap=cap, st=st, sp=spd, cl=sp_.get('latency_cl_value')))
    extra['ram'] = (rams, 'or')
if has('ssd') or has('hdd'):
    stos = []
    for it in (L('ssd') if has('ssd') else []):
        sp_ = it['specs']; bus = sp_.get('ssd_type_bus_bus_with_version_bus_name'); fam = sp_.get('ssd_type_format_family_name')
        kind = 'NVMe' if bus == 'PCIe' and fam in ('M.2', 'Tarjeta PCIe') else 'SATA' if bus == 'SATA' and fam in ('2.5"', 'M.2', 'mSATA', '3.5"') else None
        if not kind: continue
        ver = sp_.get('ssd_type_bus_bus_with_version_version') or '0'
        stos.append(dict(n=clean(it['name']), sid=it['id'], kind=kind, cap=sp_.get('capacity_value') or 0, iface=f"{fam} {bus} {ver if kind == 'NVMe' else ''}".strip(),
                         pcie=int(float(ver)) if kind == 'NVMe' and re.match(r'^[\d.]+$', ver) else 0, dram=sp_.get('has_dram_name')))
    for it in (L('hdd') if has('hdd') else []):
        sp_ = it['specs']
        if sp_.get('type_name') not in ('HDD', 'Híbrido') or sp_.get('size_value') not in (2.5, 3.5): continue
        stos.append(dict(n=clean(it['name']), sid=it['id'], kind='HDD', cap=sp_.get('capacity_value') or 0, iface=f"SATA · {sp_.get('size_value')}\" · {sp_.get('rpm_value') or '?'} RPM", pcie=0))
    extra['sto'] = ([x for x in stos if x['cap'] >= 30], 'os')
if has('psu'):
    EFF = {'80PLUS': 'White', '80PLUS Bronze': 'Bronze', '80PLUS Silver': 'Silver', '80PLUS Gold': 'Gold', '80PLUS Platinum': 'Platinum', '80PLUS Titanium': 'Titanium'}
    psus = []
    for it in L('psu'):
        sp_ = it['specs']; w = sp_.get('power_value') or 0
        if w < 200: continue
        psus.append(dict(n=clean(it['name']), sid=it['id'], w=w, ff='SFX' if sp_.get('size_name') == 'SFX' else 'ATX', eff=EFF.get(sp_.get('certification_name'), 'Sin certificación'),
                         mod='Sí' if sp_.get('is_modular') else 'No'))
    extra['psu'] = (psus, 'op')
if has('case'):
    CFF = {'Extended ATX': ['EATX', 'ATX', 'mATX', 'ITX'], 'ATX': ['ATX', 'mATX', 'ITX'], 'Micro ATX': ['mATX', 'ITX'], 'Mini ITX': ['ITX']}
    def slots_len(lst):
        best = 0
        for y in lst or []:
            m = re.match(r'(\d+)\s*x\s*(\d+)\s*mm', y.get('unicode', ''))
            if m and int(m.group(2)) in (120, 140): best = max(best, int(m.group(1)) * int(m.group(2)))
        return min(best, 420)
    def case_fans(sp_):
        fs = {}
        for key, pos in (('frontal_fan_slots', 'f'), ('top_fan_slots', 't'), ('rear_fan_slots', 'r'), ('bottom_fan_slots', 'b'), ('side_fan_slots', 's')):
            v = [[y.get('quantity') or 1, y.get('fan_mm')] for y in sp_.get(key) or [] if y.get('fan_mm') in (80, 92, 120, 140, 200)]
            if v: fs[pos] = v
        inc = [[y.get('quantity') or 1, y.get('fan_mm')] for y in sp_.get('included_fans') or [] if y.get('fan_mm')]
        return dict(fs=fs, inc=inc, incn=sp_.get('included_fan_count') or sum(q for q, _ in inc))
    cases = []
    for it in L('case'):
        sp_ = it['specs']; fmt = sp_.get('largest_motherboard_format_format_name')
        if fmt not in CFF: continue
        gl, ch = sp_.get('max_video_card_length') or 0, sp_.get('max_cpu_cooler_height') or 0
        rad = max(slots_len(sp_.get('frontal_fan_slots')), slots_len(sp_.get('top_fan_slots')))
        rad = {280: 280, 360: 360, 420: 420, 240: 240, 120: 120, 140: 140}.get(rad, 360 if rad > 360 else 240 if rad > 240 else rad)
        est = []
        if not gl: gl = {'Extended ATX': 400, 'ATX': 360, 'Micro ATX': 330, 'Mini ITX': 320}[fmt]; est.append('gpu')
        if not ch: ch = {'Extended ATX': 175, 'ATX': 165, 'Micro ATX': 160, 'Mini ITX': 140}[fmt]; est.append('cool')
        if not sp_.get('frontal_fan_slots') and not sp_.get('top_fan_slots'): rad = 240; est.append('rad')
        cases.append(dict(n=clean(it['name']), sid=it['id'], type={'Extended ATX': 'E-ATX', 'ATX': 'ATX', 'Micro ATX': 'Micro-ATX', 'Mini ITX': 'Mini-ITX'}[fmt],
                          ff=CFF[fmt], gpu=gl, coolH=ch, rad=rad, psu=['SFX'] if fmt == 'Mini ITX' else ['ATX', 'SFX'],
                          est=est + (['psu'] if fmt == 'Mini ITX' else []), vol=None, **case_fans(sp_)))
    extra['case'] = (cases, 'ok')
if has('cool'):
    cools = []
    for it in L('cool'):
        sp_ = it['specs']; n = clean(it['name'])
        socks = sorted({SOCK[y['socket_name']] for g in sp_.get('grouped_sockets') or [] for y in g.get('sockets', []) if y.get('socket_name') in SOCK})
        if not socks: continue
        if sp_.get('type_name') == 'Refrigeración líquida':
            m = re.search(r'\b(120|240|280|360|420)\b', n); rad = int(m.group(1)) if m else 240
            cools.append(dict(n=n, sid=it['id'], kind='aio', rad=rad, h=0, tdp={120: 160, 240: 230, 280: 260, 360: 300, 420: 330}[rad], sock=socks))
        else:
            h = sp_.get('height') or 0
            tdp = 95 if (h and h < 80) else 250 if re.search(r'NH-D15|Peerless Assassin|Phantom Spirit|Dark Rock Pro|AK620|Doble torre|Dual Tower', n, re.I) else 160 if h >= 150 else 130
            cools.append(dict(n=n, sid=it['id'], kind='air', rad=0, h=h or 155, hest=not h, tdp=tdp, sock=socks))
    extra['cool'] = (cools, 'oh')
if has('fan'):
    fans = []
    for it in L('fan'):
        sp_ = it['specs']; sz = sp_.get('size_value')
        if sz not in (80, 92, 120, 140, 200): continue
        il = sp_.get('illumination_name') or 'No'
        rgb = 'No' if il == 'No' else 'ARGB' if 'ARGB' in il.upper() else 'RGB' if il in ('RGB', 'Multicolor') else 'LED ' + il.lower()
        con = [c['name'] for c in sp_.get('power_connectors') or []]
        fans.append(dict(n=clean(it['name']), sid=it['id'], sz=sz, pk=sp_.get('included_fan_count_value') or 1, rpm=sp_.get('rpm') or None,
                         cfm=sp_.get('airflow') or None, sp=sp_.get('static_pressure') or None, db=sp_.get('noise_level') or None,
                         rgb=rgb, pwm=any('4' in c for c in con), con=con, hub=bool(sp_.get('includes_hub')), bear=sp_.get('bearing_name') or None))
    extra['fan'] = (fans, 'ov')

def dedup(L3):
    seen, o = set(), []
    for x in L3:
        if x['n'].lower() in seen: continue
        seen.add(x['n'].lower()); o.append(x)
    return o
cpus, gpus, mbs = dedup(cpus), dedup(gpus), dedup(mbs)
out = {}
for cat, L3, pre in (('cpu', cpus, 'oc'), ('gpu', gpus, 'og'), ('mb', mbs, 'om')):
    L3.sort(key=lambda x: x['n'].lower())
    for i, x in enumerate(L3): x.update(id=f'{pre}{i}', p=0, pn=0, of=[], ns=0, old=1)
    out[cat] = L3
with open(OUT, 'w') as f:
    f.write('{' + ',\n'.join(f'"{c}":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in L3) + '\n]' for c, L3 in out.items()) + '}\n')
for cat, (L3, pre) in extra.items():
    L3 = dedup(L3); L3.sort(key=lambda x: x['n'].lower())
    for i, x in enumerate(L3): x.update(id=f'{pre}{i}', p=0, pn=0, of=[], ns=0, old=1)
    fn = os.path.join(os.path.dirname(OUT), f'old_{cat}.json')
    with open(fn, 'w') as f: f.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in L3) + '\n]\n')
    print(cat, len(L3), os.path.getsize(fn), 'bytes')
print({c: len(v) for c, v in out.items()}, 'gref', round(gref, 2), 'r_tf', round(r_tf, 3), os.path.getsize(OUT), 'bytes')
