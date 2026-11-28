# Día 27 — Hilo de 5 tweets

Mapa: *Los Dos Mapas de la Vida* — Museos, ciencia ciudadana y el sesgo ornitológico en 3,570 millones de registros de GBIF.

---

**1/5 — De qué trata**

¿Qué vemos cuando miramos el mapa global de la biodiversidad? 🌍🦜

Para el Día 27 del #30DayMapChallenge (New tool) procesé los 3,570 millones de registros de GBIF en streaming con DuckDB y WebGL, sin descargar los 169.5 GB del dataset. 🧵👇

---

**2/5 — El hallazgo**

La fractura de los datos:
• 87.4% son observaciones humanas (69.9% de ellas, aves).
• 4.9% son especímenes de museos/herbarios (97.3% NO son aves).

La paradoja: con 18 veces menos registros, los museos aún dominan el 30.0% del área muestreada (67,347 hexágonos H3).

---

**3/5 — Asimetrías y sesgo ornitológico**

El mapa de la vida cambia según la región:
🇺🇸🇨🇦 Norteamérica: 93.2% ciudadana y 87.4% aves.
🇪🇺 Europa: 92.1% ciudadana, pero 34.1% plantas y 17.9% insectos (solo 37.6% aves).
🌎🌍 Sudamérica (11.7%) y África (10.9%) duplican el peso de museos; Antártida (75.7%) es eDNA y sensores.

---

**4/5 — Metodología: «New tool» sin servidor**

1️⃣ DuckDB 2.0 (httpfs) leyó 4 columnas de 122 particiones Parquet en S3 (Source Cooperative): 169.5 GB en la nube → 4.45 MB locales en 224,691 hexágonos H3 res. 4 (~1,770 km²).
2️⃣ DuckDB Spatial + STRtree cruzaron países (Natural Earth) y biomas WWF.

⚠️ Densidad ≠ riqueza de especies.

---

**5/5 — Visor WebGL interactivo y código**

Para explorar los 224,691 hexágonos en tu navegador (sin backend) usé Lonboard 0.17 (GeoArrow) + MapLibre GL y Deck.gl (10.4 MB estáticos):

🗺️ Visor 3D/capas: https://ferdorannie.github.io/Repo30DayMapChallenge2026/day27/
💻 Código: https://github.com/FerDoranNie/Repo30DayMapChallenge2026

#30DayMapChallenge #DuckDB #Lonboard #MapLibre #dataviz

---

## Imágenes sugeridas por tweet

1. Póster completo (`outputs/gallery/day27_new_tool_dos_mapas_vida.png`).
2. Recorte del Panel A + tarjeta *La Paradoja de la Huella Territorial*.
3. Recorte del Panel B (*El sesgo ornitológico*) + Panel C (*Asimetría regional*).
4. Diagrama/captura del recuadro *Flujo «New tool» sin servidor* o terminal con los tiempos de DuckDB.
5. Captura o GIF breve navegando el visor WebGL (`docs/day27/index.html`) en modo 3D o cambiando entre *Museos vs. Ciudadana* y *Sesgo Ornitológico*.

## Texto alternativo (alt text)

Póster editorial de fondo crema titulado «Los Dos Mapas de la Vida». Arriba, un mapa global en proyección Equal Earth muestra 224,691 hexágonos H3: azul para zonas dominadas por ciencia ciudadana (Norteamérica, Europa, India), rojo burdeos para especímenes de museos y herbarios (Amazonía, África tropical, Asia interior) y violeta para sensores y eDNA (océanos, Oceanía y Antártida). Abajo a la izquierda, un mapa gemelo muestra el porcentaje de aves por celda; a la derecha, barras apiladas comparan la composición taxonómica y fuente de evidencia en ocho macro-regiones.
