# Día 25 — Hilo de 5 tweets

Mapa: *¿Esto es un mapa?* — México en 45 crestas: el relieve del país dibujado como una cordillera (Is this a map?).

---

**1/5 — La pregunta**

¿Esto es un mapa? Sí. Y también es una cordillera.

45 perfiles de altitud —uno por paralelo— apilados de norte a sur. Sin fronteras ni costas dibujadas: sólo el relieve de México, que al superponerse dibuja el país.

Día 25 del #30DayMapChallenge 🧵

---

**2/5 — Cómo leerlo**

Cómo leerlo: el eje horizontal es la longitud; el vertical, la latitud. La altura de cada cresta es la altitud a lo largo de ese paralelo, comprimida para que los 5,636 m del Pico de Orizaba quepan junto a los 350 m de Yucatán. El mar es el papel.

---

**3/5 — Lo que emerge**

Sin dibujar una sola frontera aparecen:

• El Golfo de California, que separa Baja California de la Sierra Madre Occidental.
• Yucatán como una losa casi plana.
• El Eje Neovolcánico como el tramo más alto.

48,330 muestras de altitud bastan.

---

**4/5 — Metodología**

Metodología: 408 teselas Terrarium de AWS Terrain Tiles (zoom 8, ~1.1 km/px) → mosaico → malla de 0.01° con máscara nacional.

45 paralelos (14.9–32.5°N) × 1,074 puntos = 48,330 altitudes. Altura ∝ altitud^0.62; color = perspectiva aérea.

---

**5/5 — Fuentes y código**

Fuentes y código abiertos:
📊 AWS Terrain Tiles / Mapzen (SRTM, 3DEP, GMTED, ETOPO)
🐍 Python: numpy, scipy, rasterio, matplotlib
🔗 github.com/FerDoranNie/Repo30DayMapChallenge2026

#30DayMapChallenge #Día25 #México

---

## Imágenes sugeridas

1. Póster completo (adjunto al primer tweet).
2. Recorte de la península de Baja California y el Golfo de California, donde se ve que son dos cadenas separadas.
3. Recorte de la península de Yucatán: la pila de líneas casi planas junto a los 5,000 m del Eje Neovolcánico.
4. Recorte del inset «El mismo país, cortado en franjas» con las 45 líneas de corte y la franja marcada.
5. Póster completo, otra vez, para cerrar el hilo.

## Texto alternativo (alt text)

Póster horizontal sobre papel crema titulado «¿Esto es un mapa?». Ocupa casi toda la lámina una cordillera dibujada con 45 perfiles de relieve apilados de norte a sur: cada perfil es la silueta de la altitud de México a lo largo de un paralelo, con relleno azul translúcido que va del azul pálido del norte al azul profundo del sur. La superposición de las 45 siluetas dibuja el contorno del país sin fronteras ni costas, desde la península de Baja California hasta Yucatán. Etiquetas en negro marcan la Sierra Madre Occidental, la Sierra Madre Oriental, el Eje Neovolcánico Transversal, la Sierra Madre del Sur, Baja California y Yucatán; pequeños puntos color crema señalan las cumbres de más de 4,000 m. En el ángulo inferior izquierdo, un pequeño mapa de México con 45 líneas horizontales explica el corte. A la derecha, el texto «Cómo leerlo», una barra de la perspectiva aérea y la ficha técnica.
