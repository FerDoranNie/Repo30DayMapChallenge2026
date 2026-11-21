# Día 21 — OpenStreetMap (21 de noviembre de 2026)

- **Eje temático:** 🇲🇽 México
- **Concepto del mapa:** *Oasis urbanos* — accesibilidad peatonal a parques y áreas verdes en ocho ciudades de México
- **Fuentes de datos:**
  - **OpenStreetMap** vía Overpass API (© OpenStreetMap contributors, ODbL): red caminable (`footway`, `pedestrian`, `living_street`, `residential`, `unclassified`, `path`, `steps`), conectoras viales (`primary`, `secondary`, `tertiary`, `trunk`, `service`) y polígonos de áreas verdes (`leisure=park|garden|playground`, `landuse=forest|meadow|recreation_ground|village_green|grass con nombre`, `natural=wood`). Se excluyen reservas naturales y sierras protegidas, que no son espacio verde urbano.
  - **Límites administrativos:** Nominatim / OSM; polígonos de alcaldías y municipios (`boundary=administrative`, `admin_level=6`). Para la Ciudad de México se usa el límite de la entidad (relación 1376330) y sus 16 alcaldías.

## Notas y Metodología

1. **Descarga (`01_download_data.py`):**
   - Una consulta Overpass por ciudad devuelve, con geometría completa (`out geom`), los *ways* de la red caminable y los polígonos verdes (incluidas las *relations* multipolígono, que en México concentran los parques grandes).
   - Se descargan las vías conectoras en un segundo paso (`01b_download_links.py`). Sin ellas el grafo peatonal se fragmenta en supermanzanas: al añadirlas, el componente principal pasó de ~16% a ~98% de los nodos (Querétaro).
    - Los datos crudos se guardan comprimidos en `data/raw/day21/`.
    - La **Ciudad de México** se descarga en cinco teselas (`01c_download_cdmx_tiles.py`) porque su consulta única excede el tiempo de espera de Overpass; cada tesela se cachea en `data/raw/day21/cdmx_tiles/` para poder reanudar sin repetir trabajo.

2. **Grafo y cálculo (`02_process_data.py`):**
   - Nodos deduplicados por coordenada (7 decimales ≈ 1 cm) y aristas con longitud geodésica (*haversine*).
   - Áreas verdes: se descartan las privadas (`access=private|no`), los campos de golf y los polígonos menores a **0.5 ha** (criterio de la OMS para espacio verde urbano), así como el césped sin nombre (camellones y glorietas).
   - Nodos fuente: los de la red a **≤80 m** de un área verde (o dentro de ella).
   - **Dijkstra multi-fuente** (`scipy.sparse.csgraph`) desde todos los nodos fuente simultáneamente; el tiempo de caminata usa 4.8 km/h (80 m/min). Las celdas sin ruta se clasifican como desierto verde (tope 20 min).
   - Agregación por **hexágono H3 resolución 8** (~0.74 km²): mediana del tiempo de los nodos de cada celda. Se considera **mancha urbana** toda celda con ≥4 nodos y ≥6 km de red vial, y se recorta al límite municipal; se conserva la aglomeración continua más grande.

3. **Póster (`03_poster.py`):**
   - Ocho ciudades en pequeños múltiplos con proyección métrica (EPSG:6372), escala gráfica y porcentaje de mancha urbana a ≤10 minutos.
   - Ranking nacional de cobertura por rangos de tiempo (≤5, 5–10, 10–15 y >15 min) y bloque de lectura con leyenda continua y cifras ponderadas por área.
   - Los paneles incorporan los **polígonos de alcaldías (CDMX) y municipios** (`01d_download_admin.py`, `boundary=administrative`, `admin_level=6`): se dibujan como líneas claras con halo sobre la trama y como líneas tenues los municipios vecinos, que dan contexto metropolitano.
   - Estilo atlas: papel crema (`#F7F4EB`), marco azul atlas pálido (`#DCE6F2`), trama urbana en piedra clara y escala verde → ladrillo para el gradiente oasis → desierto.

## Hallazgos principales

| Ciudad | Mancha urbana (km²) | ≤5 min | ≤10 min | >15 min | Mediana (min) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Monterrey | 164 | 67 % | 88 % | 3 % | 3.0 |
| Guadalajara | 123 | 47 % | 83 % | 7 % | 5.3 |
| Querétaro | 99 | 54 % | 81 % | 8 % | 4.7 |
| Mérida | 263 | 43 % | 72 % | 14 % | 5.8 |
| Ciudad de México | 654 | 37 % | 58 % | 28 % | 7.9 |
| Puebla | 226 | 24 % | 44 % | 43 % | 12.4 |
| Tijuana | 230 | 17 % | 41 % | 42 % | 12.3 |
| León | 220 | 13 % | 33 % | 52 % | 15.7 |

- **1,979 km² de mancha urbana** analizada en ocho ciudades: **59 % está a ≤10 minutos caminando** de un área verde y **35 % a ≤5 minutos**.
- El patrón dominante es **centro–periferia**: el oasis verde se concentra en los centros históricos y los corredores consolidados, mientras la periferia de crecimiento reciente (y las zonas de pendiente o barranca) concentra el "desierto verde". En la CDMX el contraste se lee alcaldía por alcaldía: el poniente y el centro concentran el verde, y el oriente (Iztapalapa, Tláhuac) el déficit.
- **Monterrey, Guadalajara y Querétaro** aparecen como las ciudades mejor servidas (81–88 % a ≤10 min); **León, Tijuana y Puebla** como las más críticas (33–44 %).
- El panel de **acceso vs. mapeo** mostró que parte de la diferencia entre ciudades es también **densidad de mapeo de áreas verdes en OSM**: León y Puebla tienen menos de 4 % de su mancha urbana con verde mapeado, frente a 37 % en la CDMX o 36 % en Monterrey. La comparación entre ciudades debe leerse con esa cautela.


## Advertencias de interpretación

- La red peatonal de OSM **no es exhaustiva**: en zonas de urbanización informal, fraccionamientos cerrados o calles sin mapear el grafo puede estar incompleto y sobreestimar el tiempo de caminata.
- El indicador mide **acceso al área verde más cercana**, no su calidad, tamaño, equipamiento ni seguridad; un parque de 0.5 ha cuenta igual que un bosque urbano de 100 ha.
- El área de estudio es el **municipio central** de cada ciudad (o la entidad completa en la CDMX), no la zona metropolitana; la comparación entre ciudades está acotada a esos límites.
- La velocidad de 4.8 km/h es un promedio; no se modelan pendientes, banquetas inexistentes, cruces peligrosos ni barreras físicas.
- En la **Ciudad de México** el grafo se armó sin las vías conectoras (la consulta excedía el límite de Overpass y se dividió en cinco teselas): el 79 % de los nodos resulta alcanzable, por lo que su cobertura puede estar ligeramente subestimada.

## Salidas

- `outputs/high_res/day21_openstreetmap_oasis_urbanos.png` / `outputs/gallery/day21_openstreetmap_oasis_urbanos.png`
- `outputs/gallery/day21_openstreetmap_ciudades.mp4` / `outputs/gallery/day21_openstreetmap_ciudades.gif` (recorrido de 30 s por las ocho ciudades, con leyenda fija arriba a la derecha)
- `data/processed/day21/<ciudad>_hexes.csv`, `data/processed/day21/resumen_ciudades.csv`
- `data/raw/day21/admin_<ciudad>.geojson` (límites de alcaldías y municipios)
