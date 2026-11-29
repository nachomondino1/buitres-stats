# Buitres stats

Pipeline de datos del equipo: Excel/Google Sheet → `export_data.py` → `data.json` → sitio
estático con filtros (ver `SPEC_buitres_v3.md`).

## Setup

```
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

## Comandos


## Fase 1 — generar Buitres_v3.xlsx

1. `python scripts/build_v3.py` — (re)genera `scripts/propuesta_jugadores.csv` separando
   `jugadores.nombre` en nombre/apellido/apodo/origen. Revisá los casos marcados `ambiguo`
   y corregí el CSV a mano si hace falta.
2. `python scripts/build_v3.py --build` — con el CSV ya confirmado, construye
   `data/Buitres_v3.xlsx` a partir de `data/Buitres_v2.xlsx` (borra hojas de visualización
   y columnas helper, reconstruye `jugadores`, reindexa `checks`).
3. Abrir `data/Buitres_v3.xlsx` en Excel real (no LibreOffice) para que recalcule las
   fórmulas y confirmar 0 errores antes de importarlo a Google Sheets.

## Fase 2 — generar data.json

```
python export_data.py data/Buitres_v3.xlsx --out site/data/data.json
```

Lee `Buitres_v3.xlsx`, valida y escribe `site/data/data.json` (no se versiona, se genera).
Si hay algún **ERROR** de validación (datos rotos: FK, duplicados, fuera de enum, etc.) no
escribe nada y corta con exit 1 — hay que corregir el dato en el Excel/Sheet, no el script.
Los **WARNING** (partido incompleto, link descartado, etc.) se imprimen y quedan en
`meta.warnings` del JSON; el export sigue.

## Fase 3 — ver el sitio local

```
python3 -m http.server 8008 --directory site
```

Y abrir `http://localhost:8008`. No sirve abrir `site/index.html` directo con doble clic
(`file://`): `fetch("data/data.json")` lo bloquea el navegador por CORS, hace falta un
servidor. Los filtros quedan en la URL (`?tipo=Torneo&competencia=Apertura+2026&ultimos=5`), así que un link
específico se puede compartir tal cual.

## Flujo semanal

Después de cada partido:

1. Cargar el partido (resultado, alineación y goles) en el Google Sheet.
2. Esperar a la corrida automática (domingo y lunes de marzo a diciembre, solo publica si algo cambió) o
   correr "Sync data" a mano (Actions → Sync data → Run workflow). Es una sola corrida que:
   1. trae de la API de North Champ la tabla de cada torneo y el próximo partido del equipo
      con los resultados del rival (`scripts/actualizar_torneos.py`);
   2. exporta el Sheet a `site/data/data.json`;
   3. publica el sitio.
3. Listo: el sitio muestra el partido nuevo, la tabla al día y el panel "Próximo partido".
   El análisis del rival no se guarda: se calcula en el navegador con esos datos.

Para tener en cuenta:

- Si la API de North Champ falla, el deploy sigue igual con las últimas fotos de `torneos/`
  (pueden estar viejas). El error queda en el log del paso "Actualizar torneos".
- Las fotos nuevas viven solo en el sitio publicado; el workflow no las commitea al repo.
  Para guardar la tabla final de un torneo, correr el script en local y commitear `torneos/`.
- Si la fecha del próximo partido ya pasó y todavía no se corrió el sync, el panel
  "Próximo partido" se esconde solo (no muestra un rival viejo).

## Torneos (tabla de posiciones de la liga)

La vista Partidos muestra la tabla de cada torneo (Apertura 2026, Clausura 2026...).
Esas tablas son una "foto" guardada en `torneos/<id_torneo>.json` (versionada, así el
historial queda aunque la liga lo saque de su sitio). Se generan con la API que usa la
página de posiciones de North Champ:

```bash
./venv/bin/python scripts/actualizar_torneos.py        # todos los de torneos.json
./venv/bin/python scripts/actualizar_torneos.py 3991   # solo uno
```

Si queda un partido por jugar, la foto también trae el próximo rival y sus resultados
(para el panel "Próximo partido" de la vista Partidos). El workflow "Sync data" corre este script
solo antes de exportar, así que cada vez que se dispara (push a `main` o "Run workflow")
el sitio sale con la tabla y el próximo rival al día; si la API falla, usa las fotos
commiteadas. Para guardar el historial de un torneo, commitear los `torneos/*.json`
(sobre todo al terminar cada torneo). Para sumar un torneo nuevo, agregar su `id_torneo` (el número al final
del link `...torneos_zona_posiciones.html?id_torneo=3991`) a `torneos.json`, correr el
script y commitear.

## Tests

```
./venv/bin/python3 -m pytest        # export + schema + paridad JS/Python
cd site && node --test              # stats.js (también corre desde test_parity.py)
```

## Checks (control de calidad de carga)

La hoja `checks` de `Buitres_v3.xlsx` debería estar toda en 0 / "OK". Si un partido queda
en "REVISAR" es porque los goles cargados no coinciden con el marcador, o la alineación
tiene menos de 7 o más de 11 jugadores — hay que revisar esas filas en `goles`/`alineaciones`,
no editar el marcador de `partidos` para que coincida.

## Actualizar el sitio después de cargar un partido

El equipo juega solo los sábados, así que **no hay cron**: actualizar el sitio
después de cargar un partido es un paso manual (si el ritmo de carga cambia, se
puede agregar un cron en `.github/workflows/sync_data.yml`, ver el comentario ahí).

1. Cargar el partido en el Google Sheet (`partidos`, `alineaciones`, `goles`) y
   revisar la hoja `checks` (sección de abajo).
2. En GitHub: pestaña **Actions** > workflow **Sync data** (barra lateral izquierda) >
   botón **Run workflow** (arriba a la derecha) > **Run workflow** de nuevo para
   confirmar.
3. Esperar ~1 minuto (dos jobs: `test` y `deploy`) y refrescar
   [el sitio](https://nachomondino1.github.io/buitres-stats/).

Si el job `deploy` falla (aparece una ❌ en la pestaña Actions), el sitio **no se
toca** — sigue la versión anterior publicada. El motivo casi siempre es un ERROR
de validación (dato roto: FK, duplicado, fuera de enum, etc.); el log del job
dice cuál.

## Publicar (CI/CD) — setup de Google

Ya hecho (service account, Sheet compartido, secrets `GOOGLE_SA_JSON`/`SHEET_ID`
y variable `GSHEETS_LISTO=true` en GitHub, Pages en modo "GitHub Actions"). Queda
documentado por si hay que rehacerlo (rotar la clave, otra cuenta, etc.):

1. Crear un Google Sheet **nuevo** importando `Buitres_v3.xlsx` (Archivo > Importar >
   Reemplazar hoja de cálculo). El Sheet viejo (ancho) queda como archivo histórico,
   sin tocar.
2. Crear un proyecto en [Google Cloud Console](https://console.cloud.google.com/) y
   habilitar la API de Google Sheets (buscar "Google Sheets API" > Enable). La consola
   cambia de vez en cuando — si estos pasos no coinciden con lo que ves, buscá
   "enable Google Sheets API service account" en la documentación oficial vigente.
3. Crear una service account (IAM & Admin > Service Accounts > Create) y generar una
   clave JSON (Keys > Add key > JSON). **No commitear ese archivo ni pegarlo en el chat.**
4. Compartir el Google Sheet nuevo (paso 1) con el email de la service account
   (termina en `...iam.gserviceaccount.com`), como lector.
5. En GitHub: Settings > Secrets and variables > Actions:
   - Secret `GOOGLE_SA_JSON`: contenido completo del JSON de la service account.
   - Secret `SHEET_ID`: el ID del Sheet (está en su URL, entre `/d/` y `/edit`).
   - Variable `GSHEETS_LISTO` = `true`: recién ahí el job `deploy` del workflow se activa.
6. En GitHub: Settings > Pages > Source: "GitHub Actions".

Probar el backend en una máquina local, sin pasar por CI:

```
GOOGLE_SA_JSON="$(cat ruta/a/la/clave.json)" SHEET_ID="el_id_del_sheet" \
  python export_data.py --backend gsheets --out /tmp/data.json
```

Si algo no sale, revisar primero lo más común: la service account no tiene acceso de
lector al Sheet (paso 4), o faltan/están mal escritos los encabezados de alguna hoja.

## Otros scripts

```
python scripts/generar_copia_jugadores.py data/estadisticas_buitres.xlsx estadisticas_buitres_form.xlsx
```

Genera una copia del Excel maestro para compartir con el plantel, sin la columna de análisis.

`scripts/archivo/` tiene scripts de uso único que ya cumplieron su función (p.ej.
`migrar_buitres.py`, que migró el Excel viejo formato ancho a Buitres_v2) — quedan
documentados ahí por si hace falta repetir algo parecido, pero no son parte del
pipeline activo.
