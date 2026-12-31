# MiCompu Build

Armador de PC con revisión de compatibilidad, FPS estimados y precios actualizados de tiendas chilenas (datos de [SoloTodo](https://www.solotodo.cl)).
Se publica en Firebase Hosting: https://micompu-build.web.app

## Estructura

| Carpeta / archivo | Qué es |
|---|---|
| `public/index.html` | La página completa (un solo archivo, incluye three.js para el modelo 3D) |
| `public/data/*.json` | Componentes y precios. `old*.json` = piezas descontinuadas (cambian rara vez) |
| `public/og.jpg` | Imagen que aparece al compartir el enlace |
| `public/privacidad.html`, `public/terminos.html` | Política de privacidad y términos (se abren en /privacidad y /terminos) |
| `public/vendor/three.min.js` | three.js para el modelo 3D; se carga solo al abrir «Aprender» |
| `public/robots.txt`, `public/sitemap.xml`, `public/manifest.webmanifest` | SEO e instalación como app |
| `scripts/` | Descarga y conversión de datos desde la API pública de SoloTodo |
| `firestore.rules` | Reglas del formulario de piezas faltantes: solo se pueden crear avisos |
| `.github/workflows/` | Publicación automática, vistas previas y actualización de precios |

## Cómo funciona la publicación

- **Publicar en Firebase** (`publicar.yml`): cada cambio que llega a `main` se publica. Antes baja los precios que ya están en línea para no volver a los del repositorio.
- **Vista previa** (`vista-previa.yml`): cada pull request genera un enlace de prueba que dura 7 días.
- **Revisar enlaces** (`enlaces.yml`): cada lunes revisa enlaces internos y una muestra de enlaces de tiendas; el informe queda en el resumen de la ejecución.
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

## Cambiar logos o íconos

Las imágenes se guardan 7 días en el navegador de cada visitante. Si reemplazas un logo o ícono con el mismo nombre de archivo, sube el número `?v=` en todas sus referencias (por ejemplo `?v=4` → `?v=5`) en `index.html`, `privacidad.html`, `terminos.html`, `404.html` y `manifest.webmanifest`; así todos ven el nuevo de inmediato.

## Avisos de piezas faltantes

Llegan a Firestore, colección `reportes` (consola de Firebase → Firestore Database → Datos).

## Tareas pendientes del dueño

1. **Correo de contacto**: reemplazar `[CORREO]` en `public/privacidad.html` y `public/terminos.html`.
2. **Restringir la apiKey web** (recomendado): Google Cloud Console → proyecto micompu-build → *APIs y servicios → Credenciales* → la clave «Browser key (auto created by Firebase)» →
   - *Restricciones de aplicaciones*: **Sitios web**, agregar `https://micompu-build.web.app/*` y `https://micompu-build.firebaseapp.com/*` (y tu dominio propio si lo agregas).
   - *Restricciones de API*: **Restringir clave** y marcar solo **Cloud Firestore API**.
   La clave es pública por diseño (va en la página); esta restricción evita que otros sitios la usen.
3. **Estadísticas sin cookies (opcional)**: crear una cuenta gratis en https://www.goatcounter.com, elegir un código (por ejemplo `micompu`) y escribirlo en `ANALYTICS.goatcounter` dentro de `public/index.html`. Eventos que se registran: `armado-completo`, `generador`, `mejorar`, `clic-tienda` y `aviso-pieza`.
4. **Más protección antispam (opcional)**: Firebase → *App Check* → registrar la app web con **reCAPTCHA Enterprise** y luego *Aplicar* en Cloud Firestore. Hoy el formulario ya tiene campo trampa, espera mínima de 3 s, límite de 3 avisos por hora por navegador y validación en `firestore.rules`.
5. **Revisar enlaces a mano**: `python3 scripts/revisar_enlaces.py --muestra 60`.
