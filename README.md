# MiCompu Build

Armador de PC con revisión de compatibilidad, FPS estimados y precios actualizados de tiendas chilenas (datos de [SoloTodo](https://www.solotodo.cl)).
Se publica en Firebase Hosting: https://micompu-build.web.app

## Estructura

| Carpeta / archivo | Qué es |
|---|---|
| `public/index.html` | La página completa (un solo archivo, incluye three.js para el modelo 3D) |
| `public/data/*.json` | Componentes y precios. `old*.json` = piezas descontinuadas (cambian rara vez) |
| `public/og.png` | Imagen que aparece al compartir el enlace |
| `scripts/` | Descarga y conversión de datos desde la API pública de SoloTodo |
| `firestore.rules` | Reglas del formulario de piezas faltantes: solo se pueden crear avisos |
| `.github/workflows/` | Publicación automática, vistas previas y actualización de precios |

## Cómo funciona la publicación

- **Publicar en Firebase** (`publicar.yml`): cada cambio que llega a `main` se publica. Antes baja los precios que ya están en línea para no volver a los del repositorio.
- **Vista previa** (`vista-previa.yml`): cada pull request genera un enlace de prueba que dura 7 días.
- **Actualizar precios** (`precios.yml`): 4 veces al día descarga SoloTodo, valida mínimos por categoría y publica solo si la descarga salió completa. Se puede lanzar a mano desde la pestaña *Actions* → *Actualizar precios* → *Run workflow*.

Todos usan el secreto `FIREBASE_SERVICE_ACCOUNT_MICOMPU_BUILD`, que crea el comando `firebase init hosting:github`.

## Comandos útiles (en tu computador)

```bash
npm install -g firebase-tools      # una vez
firebase login                     # una vez
firebase deploy --only hosting     # publicar a mano
firebase deploy --only firestore:rules   # subir las reglas del formulario
firebase hosting:channel:deploy prueba   # enlace de prueba temporal
python3 -m http.server -d public 8000    # probar localmente en http://localhost:8000
```

## Actualizar las piezas descontinuadas (opcional, cada varios meses)

```bash
mkdir -p work/legacy
cd work/legacy && python3 ../../scripts/solotodo_fetch_all.py && cd ../..
python3 scripts/solotodo_legacy.py work/legacy public/data/old.json
```

## Avisos de piezas faltantes

Llegan a Firestore, colección `reportes` (consola de Firebase → Firestore Database → Datos).
