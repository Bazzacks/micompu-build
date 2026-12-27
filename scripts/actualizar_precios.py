"""Actualiza los precios de MiCompu Build desde SoloTodo.
Uso: python3 actualizar_precios.py <carpeta_de_trabajo>
Necesita solotodo_fetch.py y solotodo_convert.py en la misma carpeta que este archivo.
Deja los JSON listos para publicar en <carpeta_de_trabajo>/data y termina con código 0 solo si
la descarga se ve completa (si SoloTodo falla a medias, no hay que publicar)."""
import json, os, subprocess, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(sys.argv[1]); RAW = os.path.join(WORK, 'raw'); OUT = os.path.join(WORK, 'data')
os.makedirs(RAW, exist_ok=True)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).replace(microsecond=0).isoformat()

subprocess.run([sys.executable, '-u', os.path.join(HERE, 'solotodo_fetch.py'), RAW], check=True)
subprocess.run([sys.executable, '-u', os.path.join(HERE, 'solotodo_convert.py'), RAW, OUT, now], check=True)

MIN = {'cpu': 60, 'gpu': 80, 'mb': 150, 'ram': 100, 'sto': 130, 'psu': 170, 'case': 250, 'cool': 250, 'fan': 70}  # ~50% del volumen normal
counts = {c: len(json.load(open(os.path.join(OUT, c + '.json')))) for c in MIN}
meta = json.load(open(os.path.join(OUT, 'meta.json')))
bad = [f'{c}={n} (mínimo {MIN[c]})' for c, n in counts.items() if n < MIN[c]]
print('RESUMEN', json.dumps({'actualizado': now, 'tiendas': meta.get('stores'), 'componentes': counts}, ensure_ascii=False))
if bad or (meta.get('stores') or 0) < 30:
    print('DATOS INCOMPLETOS, NO PUBLICAR:', bad, 'tiendas', meta.get('stores'))
    sys.exit(1)
print('OK: listo para publicar los archivos de', OUT)
