"""Revisa enlaces rotos de MiCompu Build.
Uso: python3 scripts/revisar_enlaces.py [--muestra 40] [--base https://micompu-build.web.app]
- Enlaces internos: archivos y rutas que deben existir en public/ (con cleanUrls de Firebase).
- Enlaces externos de las páginas HTML y una muestra de enlaces de tiendas de public/data/*.json.
Informa los que responden 4xx/5xx o no se pueden abrir. Sale con código 1 si hay internos rotos."""
import argparse, glob, json, os, random, re, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
UA = {'User-Agent': 'Mozilla/5.0 (MiCompu Build revisor de enlaces)'}

def html_links():
    out = []
    for f in glob.glob(os.path.join(ROOT, '*.html')):
        s = open(f, encoding='utf-8').read()
        s = re.sub(r'<link rel="preconnect"[^>]*>', '', s)  # preconnect no es un enlace navegable
        for m in re.finditer(r'(?:href|src)="([^"#]+)"', s):
            u = m.group(1)
            if u.startswith(('data:', 'javascript:', 'mailto:')) or '${' in u: continue
            out.append((os.path.basename(f), u))
        for m in re.finditer(r"fetch\('([^'$]+)'", s):
            if not m.group(1).endswith('_'): out.append((os.path.basename(f), m.group(1)))
    return out

def internal_ok(u):
    u = u.split('?')[0].lstrip('/')
    if not u: return True
    p = os.path.join(ROOT, u)
    return os.path.exists(p) or os.path.exists(p + '.html') or os.path.isdir(p)

def check(u):
    for method in ('HEAD', 'GET'):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA, method=method), timeout=20) as r:
                return u, r.status
        except urllib.error.HTTPError as e:
            if method == 'HEAD' and e.code in (403, 405, 501): continue
            return u, e.code
        except Exception as e:
            return u, f'error: {type(e).__name__}'
    return u, 'error'

ap = argparse.ArgumentParser(); ap.add_argument('--muestra', type=int, default=40); a = ap.parse_args()
links = html_links()
bad_int = [(f, u) for f, u in links if not u.startswith('http') and not internal_ok(u)]
ext = sorted({u for _, u in links if u.startswith('http')})
stores = []
for f in glob.glob(os.path.join(ROOT, 'data', '*.json')):
    if os.path.basename(f).startswith('old') or f.endswith('meta.json'): continue
    for x in json.load(open(f, encoding='utf-8')):
        stores += [o[3] for o in x.get('of', [])[:1] if len(o) > 3]
random.seed(1); ext += random.sample(stores, min(a.muestra, len(stores)))
with ThreadPoolExecutor(8) as ex: res = list(ex.map(check, ext))
bad_ext = [(u, c) for u, c in res if not (isinstance(c, int) and c < 400)]
print(f'Internos revisados: {sum(1 for _, u in links if not u.startswith("http"))} · rotos: {len(bad_int)}')
for f, u in bad_int: print(f'  ROTO interno en {f}: {u}')
print(f'Externos revisados: {len(ext)} · con problemas: {len(bad_ext)}')
for u, c in bad_ext: print(f'  {c}  {u}')
sys.exit(1 if bad_int else 0)
