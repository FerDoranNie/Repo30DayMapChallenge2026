# Día 26 — Water (26 de noviembre de 2026)

- **Eje temático:** México
- **Concepto del mapa:** *La sed de un país* — 286 de los 653 acuíferos de México no tienen volumen disponible de agua subterránea. El mapa colorea el déficit de cada acuífero, distingue los que extraen más de lo que recargan y estima cuánta gente vive sobre ellos.
- **Herramientas:** Python (`geopandas`, `matplotlib`, `pandas`, `shapely`) + servicios REST de CONAGUA / SEMARNAT e INEGI.
- **Proyección:** `EPSG:6372` (México ITRF2008 LCC) para el mapa y para el cálculo de superficies.
- **Salidas:**
  - Alta resolución: `outputs/high_res/day26_water_sed_de_un_pais.png` (5400 × 3480 px)
  - Galería: `outputs/gallery/day26_water_sed_de_un_pais.png` (1800 px de ancho)
  - Variante Sankey (alta resolución): `outputs/high_res/day26_water_sed_sankey.png`
  - Variante Sankey (galería): `outputs/gallery/day26_water_sed_sankey.png`

## Fuentes de Datos

1. **Límites de los 653 acuíferos:** servicio ArcGIS REST *SIGA / CONAGUA* (`sigagis.conagua.gob.mx/ArcGIS/rest/services/gca/conagua/MapServer/0`). Se descargaron los 653 polígonos con `f=json` y se convirtieron a GeoJSON.
2. **Disponibilidad media anual de agua subterránea, actualización 2023:** *Disponibilidad de los acuíferos, 2023* (SEMARNAT / CONAGUA), publicada en el DOF el **09/11/2023** (`geomaticasig1.semarnat.gob.mx/.../Disponibilidad_acuíferos__2023/FeatureServer/0`). Contiene los **286 acuíferos sin disponibilidad**, con recarga (`r`), descarga natural comprometida (`dnc`), volumen concesionado (`vcas`), extracción (`veas`), déficit (`dmanegativ`) y condición (`SOBREEXPLOTADO` / `SUBEXPLOTADO`).
3. **Población:** catálogo de localidades **AGEEML** del INEGI, con población del Censo 2020 (`data/raw/day10/AGEEML_20251141548499.csv`, usado también en el Día 10). Se asignó cada localidad al acuífero que la contiene por punto-en-polígono.

## Metodología

- **Universo:** los 653 acuíferos oficiales. La capa de geometrías (SIGA) y la de disponibilidad 2023 (SEMARNAT) se unen por la clave del acuífero; las 653 claves coinciden.
- **Déficit:** `déficit = −disponibilidad` para los 286 acuíferos sin disponibilidad (0 en el resto). El déficit acumulado es **9,316 hm³/año**.
- **Clases del mapa:** seis intervalos de déficit anual (`<1`, `1–5`, `5–20`, `20–50`, `50–150`, `>150 hm³/año`). Los 286 se traman con diagonales si su condición es **sobreexplotado** (107); los 367 con disponibilidad positiva van en azul pálido.
- **Población:** las 300 mil localidades del AGEEML se intersectan con los acuíferos y se suma `POB_TOTAL`. El total capturado sobre los 653 acuíferos es **125.8 millones de habitantes** (99.8% del Censo 2020), lo que valida el método; **77.6 millones (62%)** viven sobre acuíferos sin disponibilidad.
- **Superficies:** calculadas en `EPSG:6372`; los 286 acuíferos en déficit suman **792,616 km²** (41% de la superficie con acuíferos definidos).
- **Composición:** póster 18 × 11.6 in a 300 dpi; lienzo crema, panel oceánico azul atlas, rampa terracota para el déficit y trama para la sobreexplotación. Se añaden barra de escala, etiquetas de los acuíferos mayores y una cifra destacada (Río Bravo concentra 40% del déficit).

## Variante Sankey

`04_plot_map_sankey.py` recompone la lámina: el mapa completo de los 653 acuíferos queda a la izquierda y los diez mayores déficits a la derecha, como barras ordenadas. Cada uno de los diez acuíferos se marca con un punto y una guía punteada hasta un puerto numerado en el borde del mapa; de ahí sale una banda (Sankey) cuyo grosor es su déficit anual —con una escala de potencia (`d^0.62`) para que los diez flujos sean legibles— y cuyo tono sigue el orden del ranking. Así se ve de un golpe de vista **dónde está cada mayor déficit y cuánto pesa frente a los demás**.

## Hallazgos

- **286 de los 653 acuíferos (44%) no tienen disponibilidad** de agua subterránea; 107 están sobreexplotados y 179 subexplotados pero sin volumen disponible tras descargas comprometidas y concesiones.
- El déficit agregado es de **9,316 hm³/año**: en conjunto, esos 286 acuíferos reciben 21,602 hm³ de recarga y se les extraen 26,735 hm³ (124% de la recarga).
- **El déficit está muy concentrado:** los diez acuíferos más deficitarios suman 3,002 hm³/año (32% del total). Encabezan **Los Juncos, Chihuahua (523)**, la **ZM de la Ciudad de México (480)** y el **Valle de Mexicali (432)**.
- **Río Bravo** reúne 63 acuíferos sin disponibilidad y **3,688 hm³/año (40%)** del déficit nacional. Le siguen Lerma-Santiago-Pacífico (1,755 hm³), Cuencas Centrales del Norte (968) y Valle de México (900).
- Por entidad, **Chihuahua (3,063 hm³/año)** concentra un tercio del déficit, seguida de Guanajuato (677), Baja California (603), Estado de México (562) y Sonora (553).
- **77.6 millones de personas** viven sobre acuíferos sin disponibilidad; 51.4 millones sobre los 107 sobreexplotados. El Valle de México, el Bajío y las capitales del norte son los bloques de población más expuestos.
- El sur-sureste queda casi al margen: **Frontera Sur y Península de Yucatán no tienen acuíferos en déficit** y Pacífico Sur sólo 4.

## Notas y Limitaciones

- La capa de disponibilidad 2023 sólo publica los 286 acuíferos sin disponibilidad; los 367 restantes se clasifican como «con disponibilidad» sin magnitud, por lo que el mapa no gradúa su estrés.
- La población se asigna por el punto de la localidad, no por área ponderada: una ciudad grande cuenta en el acuífero donde cae su punto, aunque su mancha urbana se extienda a varios.
- Las geometrías provienen del servicio SIGA (mismos 653 acuíferos y claves); la actualización 2023 aporta los valores, no los límites.
- Cuatro acuíferos no tienen localidades asignadas (islas y zonas sin poblamiento).
- Los servicios de CONAGUA/SEMARNAT presentan problemas de cadena de certificados: `01_fetch_data.py` desactiva la verificación TLS (`verify=False`) únicamente para esas descargas.

## Reproducibilidad

```bash
python days/day26_water/01_fetch_data.py     # descarga capas oficiales (~18 MB)
python days/day26_water/02_prepare_data.py   # une, calcula déficit y población
python days/day26_water/03_plot_map.py       # genera el póster y la versión de galería
python days/day26_water/04_plot_map_sankey.py  # genera la variante Sankey
```

Archivos intermedios: `data/processed/day26/acuiferos.gpkg`, `acuiferos_atributos.csv`, `top_deficit.csv`, `rha.csv` y `stats.json`.
