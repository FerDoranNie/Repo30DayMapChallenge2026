# Día 25 — Is this a map? (25 de noviembre de 2026)

- **Eje temático:** Datos Curiosos
- **Concepto del mapa:** *¿Esto es un mapa?* — México dibujado como una cordillera: 45 perfiles de altitud (uno por paralelo) apilados de norte a sur. No hay fronteras, ni costas, ni polígonos: sólo el relieve, que al superponerse dibuja el país.
- **Herramientas:** Python (`numpy`, `scipy`, `matplotlib`, `rasterio`, `Pillow`, `geopandas`) + AWS Terrain Tiles.
- **Salidas:**
  - Alta resolución: `outputs/high_res/day25_is_this_a_map_crestas.png`
  - Galería: `outputs/gallery/day25_is_this_a_map_crestas.png`

## Fuentes de Datos

1. **Modelo Digital de Elevación:** *AWS Terrain Tiles* (Mapzen / Tilezen), codificación **Terrarium** (PNG con la elevación en los canales RGB). Teselas de zoom 8 (~1.1 km/píxel), derivadas de SRTM, USGS 3DEP, GMTED2010 y ETOPO. Se descargaron 408 teselas (x 42–66, y 102–119) y se decodificaron con `elevación = R·256 + G + B/256 − 32768`.
2. **Límite nacional:** `data/raw/day01/mexico_states.geojson` (Natural Earth / INEGI), rasterizado a la malla para enmascarar el relieve de Estados Unidos, Guatemala y Belice.

## Metodología

- **Malla:** remuestreo bilineal del mosaico de teselas a una malla regular de **0.01°** (1,961 × 3,221 celdas ≈ 2 km² por celda), en EPSG:4326.
- **Cortes:** 45 paralelos equiespaciados cada **0.4°** de latitud (14.9°N a 32.5°N).
- **Perfil:** para cada paralelo se extrae la altitud a lo largo de la longitud (1,074 muestras), se suaviza con un filtro gaussiano (σ = 0.7 px) y se dibuja como una cresta cuya altura es la altitud, **comprimida con una raíz** (`altura ∝ altitud^0.62`) para que los 5,636 m del Pico de Orizaba y los 200 m de Yucatán convivan en la misma lámina.
- **Apilado y color:** las crestas se dibujan de norte (lejos, azul pálido) a sur (cerca, azul profundo) —perspectiva aérea—; el relleno es translúcido y la silueta se traza con una línea fina, de modo que el conjunto se lee como un grabado topográfico.
- **Puntos de nieve:** las crestas cuyo punto más alto supera los 4,000 m llevan un punto crema con borde de tinta.
- **Inset:** mapa de sombreado del mismo DEM con las 45 líneas de corte; la franja marcada corresponde al Eje Neovolcánico (19.3°N).

## Hallazgos

- La silueta del país **emerge sin dibujar una sola frontera**: la costa se reconoce por el borde de las crestas y el mar por el papel desnudo.
- El **Golfo de California** parte la lámina en dos cadenas: la península de Baja California (~1,800 m máx.) corre paralela a la Sierra Madre Occidental sin tocarla.
- La **península de Yucatán** aparece como una pila de líneas casi planas (máx. ~200 m): una losa de caliza frente a la cordillera volcánica.
- El **Eje Neovolcánico** concentra las cumbres >4,000 m y se ve como el tramo de crestas más alto de la lámina; el punto más alto de la malla (5,483 m, Pico de Orizaba) queda a 19.03°N, 97.27°O.
- **48,330 muestras de altitud** (45 crestas × 1,074 puntos) bastan para reconstruir el relieve del país como una imagen.

## Reproducibilidad

```bash
python days/day25_is_this_a_map/01_fetch_data.py
python days/day25_is_this_a_map/02_plot_map.py
```
