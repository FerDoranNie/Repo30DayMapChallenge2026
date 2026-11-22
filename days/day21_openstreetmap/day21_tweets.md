# Día 21 — Hilo de 5 tweets

Mapa: *Oasis urbanos* — accesibilidad peatonal a áreas verdes en ocho ciudades de México.

---

**1/5 — De qué trata**

¿A cuántos minutos caminando tienes un parque? 🌳

Para el Día 21 del #30DayMapChallenge (OpenStreetMap) medí el tiempo peatonal al área verde más cercana en 8 ciudades de México: 1,979 km² de mancha urbana, 2.19 M de nodos de red y 4,627 polígonos verdes. 🧵

---

**2/5 — El hallazgo**

59 % de la mancha urbana está a ≤10 min caminando de un área verde; 28 % en "desierto verde" (>15 min).

Ranking: Monterrey 88 %, Guadalajara 83 %, Querétaro 81 %, Mérida 72 %, CDMX 58 %, Puebla 44 %, Tijuana 41 %, León 33 %.

Oasis al centro, desierto en la periferia.

---

**3/5 — Metodología: los datos**

Datos: OpenStreetMap vía Overpass (© contribuidores, ODbL). Red caminable (footway, residential, path, steps) más avenidas y calles de servicio.

Sin esas avenidas el grafo se parte en supermanzanas: al añadirlas, el componente principal pasó de 16 % a 98 % de los nodos.

---

**4/5 — Metodología: las decisiones**

Áreas verdes públicas de 0.5 a 10 ha (fuera reservas y sierras). Dijkstra multi-fuente desde los nodos a ≤80 m de cada polígono, a 4.8 km/h; mediana por hexágono H3 de ~0.74 km², recortado al municipio.

Cautela: OSM no está parejo; León y Puebla tienen <4 % de verde mapeado.

---

**5/5 — Fuentes y código**

📊 OpenStreetMap (Overpass) + Nominatim
💻 Python: osmnx, scipy, h3, geopandas, matplotlib
🎬 Video de 30 s con las 8 ciudades
🔗 github.com/FerDoranNie/Repo30DayMapChallenge2026

#30DayMapChallenge #OpenStreetMap #México #dataviz

---

## Imágenes sugeridas

1. Póster completo (o la CDMX con sus alcaldías).
2. Detalle del ranking nacional.
3. Detalle de la leyenda de minutos y la escala gráfica.
4. Detalle de un panel con los polígonos de alcaldías sobre la trama.
5. Fotograma del video (o el GIF de 30 s).

## Texto alternativo (alt text)

Póster de fondo crema titulado «Oasis urbanos». Ocho mapas de ciudades mexicanas —Ciudad de México, Guadalajara, Monterrey, Puebla, Mérida, Querétaro, León y Tijuana— formados por hexágonos coloreados según los minutos caminando al área verde más cercana: verde profundo en el centro y ladrillo en la periferia. Abajo, un ranking nacional de barras y una leyenda de 0 a 20 minutos.
