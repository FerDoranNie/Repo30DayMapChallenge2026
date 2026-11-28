# Día 27 — New tool (27 de noviembre de 2026)

- **Eje temático:** 🌍 Biodiversidad Mundial
- **Título:** *Los Dos Mapas de la Vida: Museos, ciencia ciudadana y el sesgo ornitológico en 3,570 millones de registros de GBIF*
- **Herramientas:** DuckDB `2.0.1` (`httpfs` + `spatial`), Uber H3 (`h3 4.2.2`, resolución 4), Lonboard `0.17.0` (GeoArrow), MapLibre GL JS `4.7.1` + Deck.gl `9.0.38`, Python (`pyarrow`, `geopandas`, `shapely`, `matplotlib`, `Pillow`).
- **Visor interactivo público (sin backend):** [https://ferdorannie.github.io/Repo30DayMapChallenge2026/day27/](https://ferdorannie.github.io/Repo30DayMapChallenge2026/day27/)
- **Salidas:**
  - Póster alta resolución: `outputs/high_res/day27_new_tool_dos_mapas_vida.png` (`5400 × 3480 px`, `300 dpi`, `10.56 MB`)
  - Póster galería: `outputs/gallery/day27_new_tool_dos_mapas_vida.png` (`1800 × 1160 px`, `2.30 MB`)
  - Visor WebGL estático (GitHub Pages): `docs/day27/index.html` + `docs/day27/data.js` (`10.38 MB`)
  - Explorador nativo Lonboard: `docs/day27/lonboard.html` (`11.45 MB`, `224,691` hexágonos) y `data/processed/day27/day27_lonboard_native.html`
  - Video demostrativo de la app WebGL (`39.9 s`, `1280 × 720`, H.264): `outputs/high_res/day27_new_tool_app_demo.mp4` (`8.94 MB`) y `outputs/gallery/day27_new_tool_app_demo.mp4` (`6.44 MB`)

---

## Fuentes de Datos

1. **GBIF Occurrence Data — Snapshot 2026-09-01 optimizado en la nube (Source Cooperative / `cboettig/gbif/2026-09/hex/`):**
   - **3,570,154,958 registros** georreferenciados y deduplicados por `gbifid`, organizados en **122 particiones Parquet** por hexágono H3 resolución 0 (`h0`), con un peso total de **169.50 GB** en S3.
2. **Natural Earth 1:50m (`data/raw/day04/ne_50m_admin_0_countries.geojson`):**
   - Límites nacionales y continentales para clasificar cada hexágono entre dominios terrestres y océanos/mares.
3. **WWF Terrestrial Ecoregions of the World 2017 (`data/raw/day08/Ecoregions2017.shp`):**
   - Asignación de reino biogeográfico (`REALM`) y bioma (`BIOME_NAME`) sobre las celdas terrestres.

---

## Metodología y Flujo Técnico («New tool» sin servidor)

1. **Streaming columnar con *projection pushdown* (`01_query_gbif_duckdb.py`):**
   - En lugar de descargar los 169.50 GB remotos, DuckDB `2.0.1` con `httpfs` consultó partición por partición las 122 rutas HTTPS leyendo **únicamente 4 columnas ligeras** (`h4`, `kingdom`, `class`, `basisofrecord`), agregando los **3,570,154,958 registros** en **224,691 hexágonos H3 resolución 4** (`~1,770 km²/celda`) en checkpoints locales reanudables que ocupan solo **4.45 MB** en disco (`1,326.38 s` de consulta acumulada).
   - Se verificó cuadre exacto sin registros excluidos (`excluded_zero_h4 = 0`): tanto la partición taxonómica (`Aves`, `Insecta`, `Plantae`, `Fungi`, `Otros animales`, `Otros/Microb.`) como la de fuente de evidencia (`HUMAN_OBSERVATION`, especímenes de colección, sensores/eDNA y otros) suman exactamente `3,570,154,958`.
2. **Enriquecimiento con DuckDB Spatial (`02_spatial_enrich_duckdb.py`):**
   - Conversión de `h4` (`UBIGINT`) a identificador hexadecimal H3 validado con `h3 4.2.2` (como respaldo limpio ante la ausencia de binario comunitario `h3` para DuckDB `v2.0.1 windows_amd64`).
   - Para activar el operador R-Tree `SPATIAL_JOIN` en DuckDB Spatial, se explotaron los multipolígonos nacionales con `UNNEST(ST_Dump(ST_MakeValid(geom)))` (`1,620` polígonos) y se ejecutó un `INNER JOIN` puro con `ST_Intersects(ST_Point(lon, lat), geom)` en `14.80 s`, seguido por la asignación de ecorregiones WWF sobre los `73,323` centroides terrestres con `shapely.STRtree` (`58.59 s`, `72,676` celdas asignadas). Cubo final exportado a `data/processed/day27/gbif_h4_global.parquet` (`31.27 MB`).
3. **Visualización GPU con Lonboard y MapLibre GL + Deck.gl (`03_build_lonboard.py` y `04_build_web_map.py`):**
   - `03_build_lonboard.py` lee el Parquet vía DuckDB → Arrow (`to_arrow_table()`) y renderiza un `H3HexagonLayer` nativo exportado a HTML autocontenido (`11.45 MB`).
   - `04_build_web_map.py` empaqueta los `224,691` hexágonos en `docs/day27/data.js` (`10.38 MB` sin comprimir, compatible tanto con `file://` local como con GitHub Pages) y genera `docs/day27/index.html` con **MapLibre GL + Deck.gl** 100% estático en GitHub Pages: 4 capas GPU intercambiables (*Museos vs. Ciudadana*, *Sesgo Ornitológico %*, *Grupo Dominante*, *Densidad log₁₀*), filtros instantáneos (*Tierra/Océano*, umbral mínimo de registros), relieve 3D extruido y vistas regionales.
4. **Póster editorial Atlas Enmarcado (`05_plot_poster.py`):**
   - Proyección **Equal Earth** sobre los `224,239` hexágonos que no cruzan el antimeridiano (`452` excluidos en `±180°` para evitar trazos horizontales), combinando el mapa protagonista epistémico (Panel A), el mapa de sesgo ornitológico (Panel B) y la comparativa de las 8 macro-regiones (Panel C).

---

## Hallazgos Principales

- **La fractura epistémica de GBIF:** Del total de **3,570,154,958 registros**, el **87.41%** (`3,120.8 M`) proviene de **observación humana** (ciencia ciudadana), apenas **4.87%** (`173.8 M`) de **especímenes de museos y herbarios**, **6.54%** (`233.6 M`) de **sensores automáticos / eDNA** (`MACHINE_OBSERVATION` y `MATERIAL_SAMPLE`) y **1.17%** de otros registros.
- **El sesgo ornitológico:** El **62.01%** (`2,213.7 M`) de toda la evidencia global en GBIF corresponde a **Aves**. De hecho, el **69.87%** de todas las observaciones humanas son aves, mientras que el **97.31%** de los especímenes preservados (`PRESERVED_SPECIMEN`) documentan **el resto de la biodiversidad** (plantas, insectos, invertebrados marinos, hongos y otros grupos).
- **La paradoja de la huella territorial:** Aunque la ciencia ciudadana multiplica por 18 el volumen de los museos, se concentra en **70,465 hexágonos (31.4%)**, mientras que los especímenes de museo/herbario siguen siendo la fuente dominante en **67,347 hexágonos (30.0%)** de la malla global (Amazonía, África tropical, Asia interior, altas latitudes y fondos marinos), y los sensores/eDNA dominan en **54,889 hexágonos (24.4%)**, sobre todo oceánicos y polares.
- **Asimetría Norte–Norte y Norte–Sur:**
  - **Norteamérica (`36.13%` global, `1,289.7 M`):** `93.20%` observación humana y **`87.36%` Aves** (`3.68%` plantas, `3.85%` insectos).
  - **Europa (`30.18%` global, `1,077.5 M`):** `92.05%` observación humana, pero solo **`37.55%` Aves**, destacando **Plantas (`34.05%`)** e **Insectos (`17.88%`)**.
  - **Océanos y mares (`18.48%` global, `659.7 M`):** `50.36%` aves marinas/costeras, `22.41%` otros animales marinos y `14.58%` sensores/eDNA.
  - **Oceanía (`5.74%`, `204.8 M`) y Antártida (`0.03%`, `0.95 M`):** lideran la transición hacia sensores automáticos y eDNA (`30.32%` y `75.71%`, respectivamente).
  - **Sudamérica (`3.44%`, `122.7 M`) y África (`2.09%`, `74.7 M`):** casi triplican la proporción global de especímenes de museos y herbarios (`11.69%` y `10.89%`).
  - **México (`953` hexágonos, `36.25 M` registros):** `77.67%` observación humana, `19.66%` especímenes de museo/herbario y `71.63%` aves.

---

## Notas Metodológicas y Limitaciones

- **Celdas costeras:** La clasificación *Tierra vs. Océano* se asigna por el centroide de cada hexágono H3 resolución 4 (`~1,770 km²`); los hexágonos costeros cuyo centroide cae en mar (como bahías de San Francisco o Nueva York) aparecen en `Océanos y mares`, aunque integren registros litorales.
- **Densidad de registros ≠ riqueza biológica:** El volumen de ocurrencias refleja intensidad de muestreo, accesibilidad y cultura de ciencia ciudadana, no el número real de especies presentes en cada celda.
- **Antimeridiano en Equal Earth:** Para el póster estático se omitieron `452` hexágonos oceánicos que cruzan `±180°` (0.20% del total de celdas) para mantener un renderizado limpio sin polígonos estirados.

---

## Reproducibilidad

```powershell
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/01_query_gbif_duckdb.py
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/02_spatial_enrich_duckdb.py
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/03_build_lonboard.py
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/04_build_web_map.py
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/05_plot_poster.py
C:\Users\fernando.dorantes\anaconda3\envs\data_engineering\python.exe days/day27_new_tool/06_record_app_video.py
```
