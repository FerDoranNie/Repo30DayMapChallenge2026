# Día 30 — Pen & paper (30 de noviembre de 2026)

- **Eje temático:** Datos Curiosos y Exploraciones Creativas / México
- **Título:** *Si el Metro del mundo pasara por la CDMX* (edición *Pen & paper*)
- **Concepto:** Comparación a **escala métrica real 1:1** de las 10 grandes redes de metro del planeta (Pekín, Shanghái, Moscú, Londres, Nueva York, Seúl, Tokio, Madrid, París y São Paulo) superpuestas sobre el Valle de México y la red del Metro CDMX, con estética de libreta de campo / tinta a mano y un **modo interactivo de dibujo a mano alzada** para trazar tus propias líneas sobre la ciudad.
- **Fuentes:** OpenStreetMap vía Overpass API (`railway=subway` y `station=subway`), contorno administrativo de la CDMX y mancha urbana de la ZMVM.

## Metodología (escala 1:1 sin distorsión de Mercator)

Para evitar que las ciudades de altas latitudes (como Moscú, Londres o París) aparezcan artificialmente infladas respecto a la CDMX (19.4° N), cada sistema se proyecta en su propia proyección **Azimutal Equidistante (`+proj=aeqd`)** centrada en su nodo histórico (Zócalo, Tokyo Station, People's Square, Tiananmen, Seoul Station, Piccadilly Circus, Times Square, Châtelet, Puerta del Sol, Okhotny Ryad y Praça da Sé) y se traslada en metros exactos al Zócalo de la CDMX.

## Flujo reproducible

1. `fetch_metros.py` — descarga en paralelo las 11 redes de metro y el contorno de la CDMX a `data/raw/day30/metros/` (con caché).
2. `process_metros.py` — proyecta las 11 redes en AEQD 1:1, simplifica geometrías, calcula radios y extensiones reales, y guarda `data/processed/day30_metros_aeqd.json`.
3. `build_interactive.py` — compila la aplicación web autocontenida `days/day30_pen_and_paper/index.html` (y copia en `docs/day30/index.html` para GitHub Pages), con:
   - Selector múltiple de las 10 ciudades del mundo a escala 1:1.
   - Arrastre libre y rotación (`-180°` a `+180°`) de las redes sobre el Valle de México.
   - Estética *Pen & paper* (papel crema, retícula de libreta y trazos orgánicos tipo estilógrafo).
   - **Modo «✏️ Dibujar»:** traza tu propia línea de metro a mano alzada sobre la CDMX, calcula km reales, coloca estaciones automáticas cada ~1.2 km y compara tu trazo contra CDMX y Shanghái.
4. `make_poster.py` — genera el póster estático editorial en `outputs/high_res/day30_pen_and_paper_metros_cdmx.png` y la versión ligera en `outputs/gallery/day30_pen_and_paper_metros_cdmx.png`.

> **Nota:** En esta carpeta también se conservan los scripts de la lámina topográfica imprimible para colorear a lápiz (`make_plate.py`, `make_color_guide.py`) como material complementario del Día 30.
