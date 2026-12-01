# 🗺️ #30DayMapChallenge 2026

Repositorio oficial de mi participación en el **#30DayMapChallenge 2026** (noviembre de 2026). Esta es mi **tercera edición consecutiva** participando en el reto cartográfico creado por Topi Tjukanov:

- 📁 **Edición 2025:** [FerDoranNie/-Repo30DayMapChallenge2025](https://github.com/FerDoranNie/-Repo30DayMapChallenge2025)
- 📁 **Edición 2024:** [FerDoranNie/Repo30DayMapChallenge2024](https://github.com/FerDoranNie/Repo30DayMapChallenge2024)

---

## 🎯 Ejes Temáticos de la Edición 2026

En esta edición los 30 mapas giran alrededor de cuatro grandes líneas de investigación y visualización espacial:

1. **🌍 Biodiversidad y Problemas Ambientales Mundiales:** Riqueza de especies, países megadiversos, deforestación, conectividad ecológica y conservación global.
2. **🇲🇽 México (Demografía, Sociedad y Medio Ambiente):** Desigualdad urbana (como la hipótesis del *Poniente rico* en las metrópolis mexicanas), estrés hídrico, transición urbano-rural e islas de calor.
3. **🦜 Información sobre Aves:** Endemismo en México, rutas migratorias continentales, ecología del plumaje, paisajes sonoros y ciencia ciudadana.
4. **💡 Datos Curiosos y Exploraciones Creativas:** Cartografía borgesiana, topónimos animales, mapas históricos estilo *vintage* y visualizaciones experimentales.

---

## 🛠️ Herramientas y Stack Tecnológico

- **R:** `sf`, `terra`, `stars`, `ggplot2`, `tmap`, `rayshader`, `biscale`, `ggridges`, `rgbif`
- **Python:** `geopandas`, `rasterio`, `xarray`, `matplotlib`, `leafmap`, `pydeck`, `h3`, `osmnx`, `duckdb`
- **SIG de Escritorio y Diseño:** QGIS, ArcGIS, Blender
- **Web / Interactivo:** Leaflet, MapLibre GL, Deck.gl, Observable, Quarto / Shiny

---

## 📅 Calendario y Progreso de los 30 Días

| Día | Fecha | Tema Oficial | Eje Temático | Mapa / Proyecto | Herramientas | Código | Estado |
| :---: | :---: | :--- | :--- | :--- | :--- | :---: | :---: |
| **01** | 01 Nov | **Points** | 🦜 Aves | Endemismo alado en México (~110 especies endémicas) | R (`sf`, `ggplot2`) | [`day01`](./days/day01_points/) | ✅ Publicado |
| **02** | 02 Nov | **Lines** | 🦜 Aves | Autopistas del cielo: Veracruz Río de Rapaces y el embudo migratorio de América | Python (`pandas`, `shapely`, `scipy`, `matplotlib`) | [`day02`](./days/day02_lines/) | ✅ Publicado |
| **03** | 03 Nov | **Polygons** | 🇲🇽 México | El escudo verde de México: 223 ANP y presión antrópica | R (`sf`, `terra`, `ggplot2`) | [`day03`](./days/day03_polygons/) | ✅ Publicado |
| **04** | 04 Nov | **Clusters** | 🌍 Bio/Amb | Clústeres de la megadiversidad: la zona más biodiversa de los 17 países más biodiversos | R (`sf`, `ggplot2`, `patchwork`, `cluster`) + GBIF API | [`day04`](./days/day04_clusters/) | ✅ Publicado |
| **05** | 05 Nov | **Senses: Sight** | 🦜 Aves | Ecología del plumaje: Riqueza cromática e iridiscencia aviar en México | R (`terra`, `sf`, `ggplot2`, `patchwork`) + GBIF & BirdColorBase | [`day05`](./days/day05_senses_sight/) | ✅ Publicado |
| **06** | 06 Nov | **Vintage** | 🌍 Bio/Amb | Cuatro naturalistas, cuatro rutas: Darwin, Humboldt, Wallace y Helia Bravo | R (`sf`, `ggplot2`, `patchwork`, `gifski`) + GBIF | [`day06`](./days/day06_vintage/) | ✅ Publicado |
| **07** | 07 Nov | **10 minute map** | 🇲🇽 México | Los primeros 10 minutos del Cenozoico: Chicxulub y el Anillo de Cenotes (11,878 cenotes y cavernas) | R (`sf`, `terra`, `ggplot2`, `patchwork`) | [`day07`](./days/day07_10_minute_map/) | ✅ Publicado |
| **08** | 08 Nov | **Utopia** | 🌍 Bio/Amb | Planeta 30×30: una utopía posible — Ecorregiones y megacorredores biológicos | R (`sf`, `ggplot2`, `patchwork`) | [`day08`](./days/day08_utopia/) | ✅ Publicado |
| **09** | 09 Nov | **Urban-rural** | 🇲🇽 México | La frontera que devora el bosque: 50 años de expansión metropolitana en México | R (`terra`, `sf`, `biscale`, `patchwork`, `gifski`, `av`) | [`day09`](./days/day09_urban_rural/) | ✅ Publicado |
| **10** | 10 Nov | **Prompting only** | 💡 Curioso | El Bestiario y Herbario Toponímico de México (16,667 localidades clasificadas) | R (`sf`, `ggplot2`, `patchwork`, `stringi`) | [`day10`](./days/day10_prompting_only/) | ✅ Publicado |
| **11** | 11 Nov | **Senses: Sound** | 🦜 Aves | El coro del amanecer en México: La ola acústica de las aves del Caribe al Pacífico (38,353 grabaciones) | R (`sf`, `terra`, `ggplot2`, `patchwork`, `gifski`, `av`) + GBIF Sound | [`day11`](./days/day11_senses_sound/) | ✅ Publicado |
| **12** | 12 Nov | **Power** | 🇲🇽 México | ⭐ **¿El Poniente siempre es más rico? Geografía cardinal del poder socioeconómico en 11 metrópolis** | R (`sf`, `ggplot2`, `patchwork`, `gifski`, `av`, `data.table`) | [`day12`](./days/day12_power/) | ✅ Publicado |
| **13** | 13 Nov | **Interactions** | 🌍 Bio/Amb | ⭐ **¿Hacia dónde drena la biodiversidad? La red global del comercio de vida silvestre (CITES)** | R (`sf`, `data.table`, `ggplot2`, `patchwork`, `gifski`, `av`) | [`day13`](./days/day13_interactions/) | ✅ Publicado |
| **14** | 14 Nov | **Borgesian map** | 💡 Curioso | El Aleph de las Ecorregiones: Mapa caligráfico con nombres científicos | Python (`shapely`, `Pillow`, `numpy`) + GBIF API | [`day14`](./days/day14_borgesian_map/) | ✅ Publicado |
| **15** | 15 Nov | **Inside out** | 🇲🇽 México | El Valle de México al revés: topografía invertida y vaso lacustre | R (`terra`, `sf`, `ragg`) | [`day15`](./days/day15_inside_out/) | ✅ Publicado |
| **16** | 16 Nov | **Collaborative map** | 🦜 Aves | El pulso de la ciencia ciudadana: eBird y Naturalista en México (18.19 M registros) | Python (`numpy`, `scipy`, `shapely`, `matplotlib`) | [`day16`](./days/day16_collaborative_map/) | ✅ Publicado |
| **17** | 17 Nov | **Light & dark** | 🦜 Aves | ⭐ **Trampas de luz: la migración nocturna del Golfo frente al resplandor de las ciudades** (45 especies, 2.23 M registros) | Python (`numpy`, `pandas`, `scipy`, `Pillow`, `matplotlib`) + NASA GIBS & GBIF | [`day17`](./days/day17_light_and_dark/) | ✅ Publicado |
| **18** | 18 Nov | **NULL** | 🌍 Bio/Amb | Terra Incognita Biológica: Vacíos de muestreo (`NULL` en GBIF) en zonas de alta vegetación | R (`terra`, `sf`, `ggplot2`, `patchwork`) + Python (`requests`) | [`day18`](./days/day18_null/) | ✅ Publicado |
| **19** | 19 Nov | **Senses: Smell** | 🇲🇽 México | ¿A qué huele la Ciudad de México? Paisaje olfativo urbano (50,152 comercios DENUE vs. 940.6 t COVs RETC 2024) | R (`sf`, `data.table`, `ggplot2`, `patchwork`, `ragg`) + Python | [`day19`](./days/day19_senses_smell/) | ✅ Publicado |
| **20** | 20 Nov | **Hexagons** | 🌍 Bio/Amb | ⭐ **El mosaico de la crisis y la vida: riqueza de vertebrados vs. huella de pérdida de cobertura arbórea en 11,854 hexágonos H3** | Python (`h3`, `rasterio`, `matplotlib`) + Map of Life & WRI/Google DeepMind | [`day20`](./days/day20_hexagons/) | ✅ Publicado |
| **21** | 21 Nov | **OpenStreetMap** | 🇲🇽 México | ⭐ **Oasis urbanos: accesibilidad peatonal a áreas verdes en ocho ciudades de México** | Python (`osmnx`, `scipy`, `h3`, `geopandas`) + Overpass API | [`day21`](./days/day21_openstreetmap/) | ✅ Publicado |
| **22** | 22 Nov | **Projections** | 🦜 Aves | ⭐ **El mundo visto por el Charrán Ártico (*Sterna paradisaea*): Spilhaus, polos y el engaño de Mercator** (17 aves, 5,721 fijaciones) | Python (`pyproj` PROJ 9.8, `geopandas`, `rasterio`, `matplotlib`) + OBIS / OBIS-SEAMAP | [`day22`](./days/day22_projections/) | ✅ Publicado |
| **23** | 23 Nov | **Senses: Taste** | 🇲🇽 México | ⭐ **El Centro Vavilov del Sabor: 66 razas nativas de maíz, teocintle, chiles, cacao y las 18 Denominaciones de Origen** | Python (`geopandas`, `shapely`, `matplotlib`) + CONABIO, GBIF & IMPI | [`day23`](./days/day23_senses_taste/) | ✅ Publicado |
| **24** | 24 Nov | **Network** | 🌍 Bio/Amb | ⭐ **Las arterias fracturadas de la Tierra: ríos conectados y fragmentados por orden de Strahler (8.48 M tramos, 35.85 M km)** | Python (`shapely`, `pyarrow`, `geopandas`, `pyproj`, `matplotlib`) + HydroRIVERS & Free-Flowing Rivers | [`day24`](./days/day24_network/) | ✅ Publicado |
| **25** | 25 Nov | **Is this a map?** | 💡 Curioso | ⭐ **¿Esto es un mapa? México en 45 crestas: el relieve del país dibujado como una cordillera** (48,330 muestras de altitud) | Python (`numpy`, `scipy`, `rasterio`, `matplotlib`, `Pillow`) + AWS Terrain Tiles | [`day25`](./days/day25_is_this_a_map/) | ✅ Publicado |
| **26** | 26 Nov | **Water** | 🇲🇽 México | ⭐ **La sed de un país: 286 de los 653 acuíferos sin agua disponible, 9,316 hm³/año de déficit y 77.6 millones de personas encima** | Python (`geopandas`, `matplotlib`, `shapely`) + CONAGUA, SEMARNAT & INEGI | [`day26`](./days/day26_water/) | ✅ Publicado |
| **27** | 27 Nov | **New tool** | 🌍 Bio/Amb | ⭐ **Los Dos Mapas de la Vida: museos, ciencia ciudadana y sesgo ornitológico en 3,570 M de registros de GBIF** | Python (`duckdb`, `lonboard`, `h3`, `shapely`, `matplotlib`) + MapLibre GL & Deck.gl | [`day27`](./days/day27_new_tool/) | ✅ Publicado |
| **28** | 28 Nov | **Senses: Feeling** | 🇲🇽 México | ⭐ **El calor que se siente: 15,046 colonias de 11 metrópolis y el mapa del suelo que arde** | Python (`geopandas`, `rasterio`, `requests`, `matplotlib`) + Landsat 8/9, CONAPO e INEGI | [`day28`](./days/day28_senses_feeling/) | ✅ Publicado |
| **29** | 29 Nov | **Raster** | 🌍 Bio/Amb | ⭐ **Catedrales entre la niebla: altura del dosel (1 m) y relieve sombreado en bosques mesófilos de México** | Python (`rasterio`, `geopandas`, `scipy`, `matplotlib`) + Meta/WRI CHM & AWS Terrain | [`day29`](./days/day29_raster/) | ✅ Publicado |
| **30** | 30 Nov | **Pen & paper** | 💡 Curioso | ⭐ **Si el Metro del mundo pasara por la CDMX: 10 grandes redes a escala real 1:1 + libreta interactiva para dibujar tu línea** | Python (`pyproj`, `shapely`, `geopandas`, `matplotlib`) + HTML5 Canvas | [`day30`](./days/day30_pen_and_paper/) | ✅ Publicado |

---

## 📂 Estructura del Proyecto

```text
Repo30DayMapChallenge2026/
├── README.md                  # Documentación general, calendario y galería visual
├── utils/                     # Plantillas de estilo y funciones auxiliares en R y Python
│   ├── theme_map2026.R
│   └── theme_map2026.py
├── data/                      # Datos crudos y procesados (ignorados en Git por tamaño)
│   ├── raw/
│   └── processed/
├── days/                      # Código reproducible y notas para cada uno de los 30 días
│   ├── day01_points/
│   ├── ...
│   └── day30_pen_and_paper/
└── outputs/                   # Mapas exportados
    ├── gallery/               # Imágenes optimizadas para la galería de este README
    └── high_res/              # Salidas en alta resolución
```

---

## 🖼️ Galería de Mapas

### Día 1
#### Constelaciones del endemismo aviar en México
![Día 1](outputs/gallery/day01_points_aves_endemicas.png)

### Día 2
#### Veracruz Río de Rapaces
![Día 2](outputs/gallery/day02_lines_veracruz_rio_rapaces.png)

### Día 3
#### Estado actual de las áreas protegidas de México
![Día 3](outputs/gallery/day03_polygons_anp_presion.png)

### Día 4
#### Centros de biodiversidad en los países megadiversos
![Día 4](outputs/gallery/day04_clusters_megadiversidad.png)

### Día 5
#### Ecología del plumaje: riqueza cromática e iridiscencia aviar en México
![Día 5](outputs/gallery/day05_senses_sight_plumaje.png)

### Día 6
#### ¿Cómo fue el viaje de 4 grandes naturalistas/científicos que cambiaron la visión de la naturaleza en el mundo?
![Día 6](outputs/gallery/day06_naturalistas_facetas.gif)

**Versión MP4:** [Cuatro facetas](outputs/gallery/day06_naturalistas_facetas.mp4) · [Darwin](outputs/gallery/day06_darwin.mp4) · [Humboldt](outputs/gallery/day06_humboldt.mp4) · [Humboldt en Nueva España](outputs/gallery/day06_humboldt_mexico.mp4) · [Wallace](outputs/gallery/day06_wallace.mp4) · [Bravo](outputs/gallery/day06_bravo.mp4)

### Día 7
#### Los primeros 10 minutos del Cenozoico: Chicxulub y el Anillo de Cenotes
![Día 7](outputs/gallery/day07_10_minute_map_chicxulub_cenotes.png)

### Día 8
#### Planeta 30×30: una utopía posible — ecorregiones y megacorredores biológicos
![Día 8](outputs/gallery/day08_utopia_planeta_30x30.png)

**Versión México:** [México 30×30](outputs/gallery/day08_utopia_mexico.png)

### Día 9
#### La frontera que devora el bosque: 50 años de expansión metropolitana en México
![Día 9](outputs/gallery/day09_urban_rural_frontera_bosque.png)

### Día 10
#### El Bestiario y Herbario Toponímico de México: Geografía de la fauna y flora en los nombres de ~300,000 localidades
![Día 10 - Versión Detalle](outputs/gallery/day10_prompting_only_detalle.png)

**Versión Atlas con pequeños múltiplos:** [Ver póster con múltiplos por taxón](outputs/gallery/day10_prompting_only_toponimos.png)

### Día 11
#### ¿Cómo es el panorama acústico de la avifauna en México?
![Día 11](outputs\high_res\day11_senses_sound_coro_amanecer.png)

### Día 12
#### ¿El Poniente siempre es más rico? Geografía cardinal del poder socioeconómico en México
![Día 12](outputs/gallery/day12_power_poniente_rico.png)

**Tour metropolitano escena a escena:** [Ver animación GIF](outputs/gallery/day12_power_ciudades_tour.gif) · [Ver video MP4](outputs/gallery/day12_power_ciudades_tour.mp4)



### Día 13
#### ¿Hacia dónde drena la biodiversidad del planeta? El comercio mundial de vida silvestre (CITES, 2015–2024)
![Día 13](outputs/gallery/day13_interactions_cites_fauna.png)

**Animación de flujos:** [GIF](outputs/gallery/day13_interactions_cites_flujos.gif) · [MP4](outputs/gallery/day13_interactions_cites_flujos.mp4) · **Video del póster (45 s):** [MP4](outputs/gallery/day13_interactions_cites_video.mp4)

### Día 14
#### El Aleph de las Ecorregiones: Mapa caligráfico de México formado por nombres científicos
![Día 14](outputs/gallery/day14_borgesian_map_aleph.png)

### Día 15
#### El Valle de México al revés: la cuenca que fue lago es hoy la cumbre de su mapa
![Día 15](outputs/gallery/day15_inside_out_valle_invertido.png)

**Variante de comparación:** [el mismo valle sin invertir](outputs/gallery/day15_inside_out_valle_derecho.png)

**Serie metropolitana (video de 40 s):** [Cuatro ciudades al revés](outputs/gallery/day15_serie_4ciudades.mp4) — [Monterrey](outputs/gallery/day15_serie_mty.png) · [Guadalajara](outputs/gallery/day15_serie_gdl.png) · [Puebla](outputs/gallery/day15_serie_pue.png) · [Valle de México](outputs/gallery/day15_serie_cdmx.png)

### Día 16
#### El pulso de la ciencia ciudadana: eBird y Naturalista en México
![Día 16](outputs/gallery/day16_collaborative_map_ciencia_ciudadana.png)

### Día 18
#### Terra Incognita Biológica: El mapa del NULL (vacíos de GBIF en zonas de alta vegetación)
![Día 18](outputs/gallery/day18_null_terra_incognita.png)

### Día 17
#### Trampas de luz: la migración nocturna del Golfo de México frente al resplandor de las ciudades
![Día 17](outputs/gallery/day17_light_and_dark_trampas_de_luz.png)


### Día 19
#### ¿A qué huele la Ciudad de México? El paisaje olfativo urbano
![Día 19](outputs/gallery/day19_senses_smell_paisaje_olfativo.png)

### Día 20
#### El mosaico de la crisis y la vida: riqueza de vertebrados y huella de pérdida de cobertura arbórea
![Día 20](outputs/gallery/day20_hexagons_crisis_y_vida.png)

*11,854 hexágonos H3 · 48% de la tierra de alta riqueza ya muestra huella de pérdida · 1,623 hexágonos en el frente crítico*

### Día 21
#### Oasis urbanos: accesibilidad peatonal a áreas verdes en ocho ciudades de México
![Día 21](outputs/gallery/day21_openstreetmap_oasis_urbanos.png)

*8 ciudades · 1,979 km² de mancha urbana · 59% a ≤10 minutos caminando de un área verde · Monterrey (88%) y Guadalajara (83%) a la cabeza; León (33%) y Tijuana (41%) a la zaga*

**Recorrido por las ocho ciudades (30 s, inicia en la CDMX):** [MP4](outputs/gallery/day21_openstreetmap_ciudades.mp4) · [GIF](outputs/gallery/day21_openstreetmap_ciudades.gif)

### Día 22
#### El mundo visto por el Charrán Ártico (*Sterna paradisaea*): Proyección Oceánica de Spilhaus, polos y el engaño de Mercator
![Día 22](outputs/gallery/day22_projections_charran_artico.png)

*17 individuos rastreados con geolocalizadores (5,721 fijaciones, de 71.6°N a 76.6°S, hasta 72,875 km) · Comparación entre Spilhaus (`+proj=spilhaus`), Acimutal Equivalente Polar (LAEA) y Mercator (`EPSG:3857`)*

### Día 23
#### El Centro Vavilov del Sabor: Agrobiodiversidad nativa y Denominaciones de Origen en México
![Día 23](outputs/gallery/day23_senses_taste_vavilov.png)

*66 razas nativas de maíz (11,526 colectas CONABIO SNIB-FY001, hasta 19 razas por hexágono), 236 colectas de teocintle silvestre, 6,162 de chiles Capsicum, 679 de cacao Theobroma y las 18 Denominaciones de Origen oficiales del IMPI*

### Día 24
#### Las arterias fracturadas de la Tierra: Ríos conectados y fragmentados por orden de Strahler
![Día 24](outputs/gallery/day24_network_rios_strahler.png)

*8,477,883 tramos fluviales (35.85 millones de km, órdenes de Strahler 1 a 10) e Índice de Conectividad Fluvial (CSI, Grill et al., Nature 2019) · 95.2% de los arroyos de cabecera (orden 1) fluyen libres frente a solo 24.4% en las grandes arterias de orden 9 · Solo 90 de los 246 ríos >1,000 km (36.6%) conservan flujo libre continuo · Comparativa anatómica: Amazonas (ord. 10, 94.8% libre), Misisipi (ord. 9, 98.3% fragmentado en ord. ≥6), Grijalva–Usumacinta (ord. 8, Usumacinta libre vs. Grijalva con 4 hidroeléctricas) y Lerma–Chapala–Santiago (ord. 6, 100% fragmentado en ord. ≥6)*

**Mapas extras independientes (sin gráficas):** [Ríos del mundo por orden de Strahler](outputs/gallery/day24_network_mundo_strahler.png) · [Cuenca del Amazonas](outputs/gallery/day24_network_region_amazonas.png) · [Cuenca del Misisipi](outputs/gallery/day24_network_region_misisipi.png) · [Cuenca Grijalva–Usumacinta](outputs/gallery/day24_network_region_grijalva_usumacinta.png) · [Cuenca Lerma–Chapala–Santiago](outputs/gallery/day24_network_region_lerma_santiago.png)

### Día 25
#### ¿Esto es un mapa? México en 45 crestas: el relieve del país dibujado como una cordillera
![Día 25](outputs/gallery/day25_is_this_a_map_crestas.png)

*45 perfiles de latitud (cada 0.4°) de un DEM de ~1 km: 48,330 muestras de altitud apiladas de norte a sur, sin fronteras ni costas dibujadas. El mar es el papel; la costa emerge del relieve.*

### Día 26
#### La sed de un país: 286 de los 653 acuíferos de México no tienen agua disponible
![Día 26](outputs/gallery/day26_water_sed_de_un_pais.png)

*286 acuíferos (44%) sin disponibilidad · 107 sobreexplotados · 9,316 hm³/año de déficit · 77.6 millones de personas viven sobre ellos · Río Bravo concentra 40% del déficit nacional*

**Variante Sankey:** [ver versión con los diez mayores déficits conectados al mapa](outputs/gallery/day26_water_sed_sankey.png)

### Día 27
#### Los Dos Mapas de la Vida: Museos, ciencia ciudadana y el sesgo ornitológico en 3,570 millones de registros de GBIF
![Día 27](outputs/gallery/day27_new_tool_dos_mapas_vida.png)

*3,570,154,958 registros globales de GBIF (snapshot 2026-09, 169.5 GB en S3) agregados en streaming con DuckDB a 224,691 hexágonos H3 res. 4 (4.45 MB locales) · 87.4% son observación humana (69.9% de ellas aves), mientras 97.3% de los especímenes de museos y herbarios documentan el resto de la vida y dominan el 30.0% del territorio muestreado · **Visor WebGL interactivo (sin backend):** [Explorar en GitHub Pages](https://ferdorannie.github.io/Repo30DayMapChallenge2026/day27/) · [Versión nativa Lonboard](https://ferdorannie.github.io/Repo30DayMapChallenge2026/day27/lonboard.html) · **Video demo de la app (Global → México, 41 s):** [MP4](outputs/gallery/day27_new_tool_app_demo.mp4)*

### Día 28
#### El calor que se siente: 15,046 colonias de 11 metrópolis mexicanas y el mapa del suelo que arde
![Día 28](outputs/gallery/day28_senses_feeling_calor.png)

*Landsat 8/9 (ST_B10) en los tres días más calurosos y despejados de la temporada seca 2024 (15 mar – 31 may) · 11 zonas metropolitanas, 15,046 AGEB y 44.5 millones de habitantes · Monterrey (50.8 °C) y León (48.5 °C) lideran; Tijuana (32.0 °C) es la más fresca · la brecha interna llega a 7.8 °C en Monterrey · **el calor de mediodía no sigue el mapa de la pobreza (ρ = +0.05)**, pero 3.5 millones de personas viven donde calor y marginación coinciden*

### Día 29
#### Catedrales entre la niebla: altura del dosel y relieve en los bosques mesófilos de México
![Día 29](outputs/gallery/day29_raster_dosel_mesofilo.png)

*8,150 km² de Bosque Mesófilo de Montaña primario (0.41% de México, INEGI Serie VII) · Tres ventanas de 16 × 16 km fusionando altura del dosel a 1 m (Meta/WRI Global Canopy Height) con relieve sombreado multidireccional (AWS Terrain Tiles z13): Sierra de Atoyac–Teotepec (Guerrero, máx. 47 m), Sierra Norte (Oaxaca, máx. 46 m) y El Triunfo (Chiapas, máx. 44 m)*

### Día 30
#### Si el Metro del mundo pasara por la CDMX (edición *Pen & paper*)
![Día 30](outputs/gallery/day30_pen_and_paper_metros_cdmx.png)

*Las 10 grandes redes de metro del planeta (Pekín, Shanghái, Moscú, Londres, Nueva York, Seúl, Tokio, Madrid, París y São Paulo) proyectadas en Azimutal Equidistante a escala métrica exacta 1:1 sobre el Valle de México con su centro histórico alineado al Zócalo (sin distorsión de Mercator) · Shanghái (831 km, radio máx. 67.1 km) abarca de Toluca a Amecameca, mientras París (246 km, 321 estaciones) concentra más estaciones en un radio menor al de la CDMX (17.8 vs. 20.6 km) · **Libreta interactiva (*Pen & paper*):** [Explorar, arrastrar, rotar y dibujar tu propia línea a mano en GitHub Pages](https://ferdorannie.github.io/Repo30DayMapChallenge2026/day30/)*



---

## 👤 Autor

**Fernando Dorantes Nieto**
- GitHub: [@FerDoranNie](https://github.com/FerDoranNie)
