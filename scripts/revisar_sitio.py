#!/usr/bin/env python3
"""Revisión completa de MiCompu Build en un navegador real.

Uso:  python3 scripts/revisar_sitio.py --url https://micompu-build.web.app [--capturas carpeta]

Revisa en ordenador, tablet y teléfono, con tema oscuro y claro:
  - errores de JavaScript y de consola, recursos propios que fallan (404/500) y bloqueos de la política de seguridad (CSP)
  - que ninguna sección se desborde a lo ancho
  - los flujos principales: Generador (animación, check, «Ver opciones», tabla), asistente «Arma tu PC ahora»,
    Armador (elegir pieza), Componentes (ficha), selector de tema, formulario de piezas faltantes (sin enviarlo)
  - imágenes propias que no cargan y fotos de SoloTodo
  - páginas legales, 404, robots, sitemap, manifiesto y encabezados de seguridad
Escribe un informe en Markdown en la salida estándar y termina con código 1 si encuentra problemas.
"""
import argparse, json, os, sys, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url', default='https://micompu-build.web.app')
ap.add_argument('--capturas', default='capturas')
ap.add_argument('--chrome', default=None, help='ruta a un Chrome ya instalado (opcional)')
a = ap.parse_args()
BASE = a.url.rstrip('/')
os.makedirs(a.capturas, exist_ok=True)
PROB, AVISOS, OK = [], [], []

def http(path, method='GET'):
    req = urllib.request.Request(BASE + path, method=method, headers={'User-Agent': 'revision-micompu'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, dict(r.headers), r.read() if method == 'GET' else b''
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()

# ---------- 1. archivos y encabezados ----------
st, h, body = http('/')
h = {k.lower(): v for k, v in h.items()}
(OK if st == 200 else PROB).append(f'Inicio responde {st}')
for k in ['content-security-policy', 'strict-transport-security', 'x-content-type-options', 'referrer-policy', 'permissions-policy']:
    (OK if k in h else PROB).append(f'Encabezado {k}: {"presente" if k in h else "FALTA"}')
for p, want in [('/privacidad', 200), ('/terminos', 200), ('/robots.txt', 200), ('/sitemap.xml', 200),
                ('/manifest.webmanifest', 200), ('/og.jpg', 200), ('/favicon.ico', 200), ('/apple-touch-icon.png', 200),
                ('/data/meta.json', 200), ('/vendor/three.min.js', 200), ('/esta-pagina-no-existe', 404)]:
    s, _, _ = http(p)
    (OK if s == want else PROB).append(f'{p} → {s} (esperado {want})')
try:
    meta = json.loads(http('/data/meta.json')[2])
    OK.append(f'Base de datos: actualizada {meta.get("built") or "?"}')
except Exception as e:
    PROB.append(f'meta.json no se puede leer: {e}')

# ---------- 2. navegador ----------
VPS = [('ordenador', {'width': 1366, 'height': 900}, False), ('tablet', {'width': 820, 'height': 1180}, True), ('telefono', {'width': 390, 'height': 844}, True)]
SECS = [('m', 'Inicio'), ('b', 'Armador'), ('c', 'Componentes'), ('g', 'Generador'), ('u', 'Mejorar mi PC')]
INIT = """window.__csp=[];document.addEventListener('securitypolicyviolation',e=>window.__csp.push(e.violatedDirective+' '+e.blockedURI));"""
FOTOS = {'ok': 0, 'mal': 0}

def check_page(pg, ctx_name, errs, bad):
    over = pg.evaluate("document.documentElement.scrollWidth>innerWidth+1")
    if over: PROB.append(f'[{ctx_name}] la página se desborda a lo ancho ({pg.evaluate("document.documentElement.scrollWidth")}px)')
    broken = pg.evaluate("""[...document.images].filter(i=>i.complete&&i.offsetParent&&!i.naturalWidth&&i.src.startsWith(location.origin)).map(i=>i.src.replace(location.origin,''))""")
    for b in broken: PROB.append(f'[{ctx_name}] imagen propia no carga: {b}')

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=a.chrome) if a.chrome else p.chromium.launch()
    for theme in ['dark', 'light']:
        for vname, vp, mob in VPS:
            name = f'{vname}/{"oscuro" if theme == "dark" else "claro"}'
            ctx = br.new_context(viewport=vp, color_scheme=theme, is_mobile=mob, has_touch=mob)
            ctx.add_init_script(INIT)
            pg = ctx.new_page(); errs, bad = [], []
            pg.on('pageerror', lambda e, errs=errs: errs.append(f'JS: {e}'))
            pg.on('console', lambda m, errs=errs: errs.append(f'consola: {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
            def on_resp(r, bad=bad):
                if r.url.startswith(BASE) and r.status >= 400: bad.append(f'{r.status} {r.url.replace(BASE, "")}')
                if 'solotodo.com' in r.url and '/picture/' not in r.url and r.request.resource_type == 'image':
                    FOTOS['ok' if r.status < 400 else 'mal'] += 1
            pg.on('response', on_resp)
            pg.goto(BASE + '/', wait_until='domcontentloaded'); pg.wait_for_selector('.mhero', timeout=45000); pg.wait_for_timeout(800)
            for k, lbl in SECS:
                pg.evaluate(f"document.getElementById('t-{k}').click()"); pg.wait_for_timeout(900)
                check_page(pg, f'{name} · {lbl}', errs, bad)
                if theme == 'dark' or vname == 'telefono':
                    pg.screenshot(path=f'{a.capturas}/{vname}-{theme}-{k}.png')
            # flujos (una vez por tamaño, en tema oscuro)
            if theme == 'dark':
                try:
                    pg.evaluate("document.getElementById('t-g').click()"); pg.wait_for_timeout(400)
                    pg.click('#g-go'); pg.wait_for_selector('.bld-go', timeout=15000)
                    pg.click('.bld-go'); pg.wait_for_selector('#g-out table.cmp', timeout=8000)
                    OK.append(f'[{name}] Generador: animación → check → «Ver opciones» → tabla')
                except Exception as e: PROB.append(f'[{name}] Generador falló: {str(e)[:160]}')
                try:
                    pg.evaluate("document.getElementById('t-m').click()"); pg.wait_for_timeout(300)
                    pg.click('text=Arma tu PC ahora'); pg.wait_for_timeout(400)
                    for _ in range(8):
                        if pg.query_selector('#v-w .bld-go'): break
                        o = pg.query_selector('#v-w .wopt')
                        if o: o.click(); pg.wait_for_timeout(250)
                        nx = pg.query_selector('#w-go') or pg.query_selector('#v-w .wnav .btn:not(.sec)')
                        try:
                            if nx: nx.click()
                        except Exception: pass
                        pg.wait_for_timeout(2500 if pg.query_selector('.bldanim') else 350)
                    pg.click('#v-w .bld-go'); pg.wait_for_selector('#v-w table.cmp', timeout=8000)
                    OK.append(f'[{name}] Asistente «Arma tu PC ahora» llega al resultado con tabla')
                except Exception as e: PROB.append(f'[{name}] Asistente falló: {str(e)[:160]}')
                try:
                    pg.evaluate("document.getElementById('t-b').click()"); pg.wait_for_timeout(300)
                    n = pg.evaluate("()=>{ B={}; render(); B.cpu=DB.cpu[5].id; render(); return document.querySelectorAll('.row.just').length }")
                    (OK if n else PROB).append(f'[{name}] Armador: elegir pieza {"resalta la fila" if n else "NO resalta la fila"}')
                    pg.evaluate("()=>{ B={}; render(); }")
                except Exception as e: PROB.append(f'[{name}] Armador falló: {str(e)[:160]}')
                try:
                    pg.evaluate("document.getElementById('t-c').click()"); pg.wait_for_timeout(800)
                    pg.click('#c-list .ci >> nth=0'); pg.wait_for_timeout(900)
                    vis = pg.evaluate("!!document.querySelector('.cd-n')")
                    (OK if vis else PROB).append(f'[{name}] Componentes: ficha {"abre" if vis else "NO abre"}')
                    if mob:  # en teléfono la ficha ocupa la pantalla: se cierra con «Volver»
                        back = pg.locator('.cdet.open >> text=Volver').first
                        if back.count() and back.is_visible(): back.click(); pg.wait_for_timeout(400)
                except Exception as e: PROB.append(f'[{name}] Componentes falló: {str(e)[:160]}')
                try:
                    pg.click('.theme button[data-t=light]'); t1 = pg.evaluate("document.documentElement.dataset.theme")
                    pg.click('.theme button[data-t=auto]')
                    (OK if t1 == 'light' else PROB).append(f'[{name}] Selector de tema {"funciona" if t1 == "light" else "NO cambia"}')
                except Exception as e: PROB.append(f'[{name}] Selector de tema falló: {str(e)[:160]}')
                try:
                    opened = pg.evaluate("()=>{ const l=[...document.querySelectorAll('a,button')].find(x=>/falta alguna pieza/i.test(x.textContent)); if(!l) return false; l.click(); return true }")
                    pg.wait_for_timeout(500)
                    if opened and pg.query_selector('#rep-form'):
                        pg.click('#rep-send'); pg.wait_for_timeout(300)
                        msgs = pg.evaluate("document.querySelectorAll('#rep-form [aria-invalid=true], #rep-form .err').length")
                        (OK if msgs else AVISOS).append(f'[{name}] Formulario de piezas faltantes abre y {"valida campos vacíos" if msgs else "no mostró validación"}')
                        pg.keyboard.press('Escape')
                    else: AVISOS.append(f'[{name}] no se encontró el enlace del formulario de piezas faltantes')
                except Exception as e: AVISOS.append(f'[{name}] Formulario: {str(e)[:160]}')
            csp = pg.evaluate("window.__csp")
            for c in sorted(set(csp)): PROB.append(f'[{name}] bloqueo de seguridad (CSP): {c}')
            for e in sorted(set(errs)): PROB.append(f'[{name}] {e[:220]}')
            for b in sorted(set(bad)): PROB.append(f'[{name}] recurso propio falla: {b}')
            ctx.close()
    # páginas secundarias
    for path in ['/privacidad', '/terminos', '/no-existe']:
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e, errs=errs: errs.append(str(e)))
        pg.goto(BASE + path); pg.wait_for_timeout(600)
        logo = pg.evaluate("[...document.images].filter(i=>i.offsetParent).every(i=>i.naturalWidth>0)")
        over = pg.evaluate("document.documentElement.scrollWidth>innerWidth+1")
        (OK if logo and not over and not errs else PROB).append(f'{path}: {"bien" if logo and not over and not errs else f"logo={logo} desborde={over} errores={errs}"}')
        pg.screenshot(path=f'{a.capturas}/pagina{path.replace("/", "-")}.png'); ctx.close()
    br.close()

tot = FOTOS['ok'] + FOTOS['mal']
if tot:
    (OK if FOTOS['mal'] <= tot * 0.1 else AVISOS).append(f'Fotos de SoloTodo: {FOTOS["ok"]} cargaron, {FOTOS["mal"]} fallaron')

print(f'# Revisión de {BASE}\n')
print(f'**{len(PROB)} problemas · {len(AVISOS)} avisos · {len(OK)} revisiones correctas**\n')
if PROB: print('## Problemas\n' + '\n'.join(f'- {x}' for x in PROB) + '\n')
if AVISOS: print('## Avisos\n' + '\n'.join(f'- {x}' for x in AVISOS) + '\n')
print('<details><summary>Revisiones correctas</summary>\n\n' + '\n'.join(f'- {x}' for x in OK) + '\n</details>')
sys.exit(1 if PROB else 0)
