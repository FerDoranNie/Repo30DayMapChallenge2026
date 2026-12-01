"""
Día 30 — Pen & Paper: Si el Metro del mundo pasara por la CDMX
Genera el mapa web interactivo autocontenido en days/day30_pen_and_paper/index.html
combinando:
  1. Comparación a escala real 1:1 de los 10 grandes metros del mundo sobre la CDMX
     (con arrastre, rotación, zoom y múltiples ciudades simultáneas).
  2. Estética de libreta de campo / tinta a mano (Pen & paper).
  3. Modo "Dibuja tu propia línea" para trazar líneas a mano alzada sobre el Valle
     de México y medirlas a escala real.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "day30_metros_aeqd.json"
OUT_HTML = ROOT / "days" / "day30_pen_and_paper" / "index.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Día 30 · Pen & Paper — Si el Metro del mundo pasara por la CDMX</title>
<style>
  :root {
    --paper: #F7F4EB;
    --paper-card: #FBF9F2;
    --ink: #0F172A;
    --ink-mid: #334155;
    --ink-sub: #475569;
    --border: #C8BFA8;
    --grid: #E4DEC9;
    --accent: #E65100;
    --pen-blue: #1D4ED8;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%;
    background: var(--paper);
    color: var(--ink);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    overflow: hidden;
  }
  .app {
    display: grid;
    grid-template-columns: 355px 1fr;
    height: 100vh;
    width: 100vw;
  }
  /* Panel lateral estilo cuaderno */
  .sidebar {
    background: var(--paper-card);
    border-right: 1.5px solid var(--border);
    display: flex;
    flex-direction: column;
    overflow-y: auto;
    padding: 18px 18px 14px 18px;
    box-shadow: 2px 0 12px rgba(15, 23, 42, 0.05);
    z-index: 5;
  }
  .kicker {
    font-size: 10.5px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--ink-sub);
    font-weight: 700;
    margin-bottom: 4px;
  }
  h1 {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 21px;
    line-height: 1.18;
    margin: 0 0 6px 0;
    color: var(--ink);
  }
  .subtitle {
    font-size: 12.2px;
    line-height: 1.42;
    color: var(--ink-mid);
    margin: 0 0 12px 0;
    padding-bottom: 10px;
    border-bottom: 1px dashed var(--border);
  }
  .section-title {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ink-sub);
    margin: 12px 0 6px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  /* Modos de interacción */
  .mode-tabs {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 5px;
    margin-bottom: 8px;
  }
  .mode-btn {
    border: 1.2px solid var(--border);
    background: var(--paper);
    color: var(--ink-mid);
    padding: 7px 6px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;
    text-align: center;
  }
  .mode-btn:hover { background: #EFEAD9; }
  .mode-btn.active {
    background: var(--ink);
    color: #F7F4EB;
    border-color: var(--ink);
  }
  .mode-btn.draw-mode.active {
    background: #1D4ED8;
    border-color: #1D4ED8;
  }
  /* Lista de ciudades */
  .city-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .city-chip {
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 6px 8px;
    border-radius: 6px;
    border: 1.2px solid var(--border);
    background: var(--paper);
    cursor: pointer;
    transition: all 0.14s ease;
    text-align: left;
  }
  .city-chip:hover { background: #EFEAD9; }
  .city-chip.active {
    background: #FFFFFF;
    border-color: var(--ink);
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.10);
  }
  .swatch {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    flex-shrink: 0;
    border: 1.5px solid rgba(15, 23, 42, 0.25);
  }
  .city-chip-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .city-name {
    font-size: 12px;
    font-weight: 700;
    color: var(--ink);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .city-km {
    font-size: 10.5px;
    color: var(--ink-sub);
  }
  /* Controles de transformación */
  .control-box {
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 9px 10px;
    margin-top: 8px;
  }
  .slider-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 11.8px;
    color: var(--ink-mid);
    margin-bottom: 6px;
  }
  .slider-row input[type="range"] {
    flex: 1;
    accent-color: var(--ink);
  }
  .btn-row {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  .small-btn {
    border: 1px solid var(--border);
    background: #FFFFFF;
    color: var(--ink-mid);
    padding: 5px 8px;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .small-btn:hover { background: #EFEAD9; color: var(--ink); }
  /* Panel de dibujo a mano */
  .draw-box {
    background: #EFF6FF;
    border: 1.2px solid #93C5FD;
    border-radius: 7px;
    padding: 9px 10px;
    margin-top: 8px;
  }
  .pen-colors {
    display: flex;
    gap: 7px;
    margin: 6px 0 8px 0;
    align-items: center;
  }
  .pen-dot {
    width: 20px;
    height: 20px;
    border-radius: 50%;
    cursor: pointer;
    border: 2px solid transparent;
    transition: transform 0.12s;
  }
  .pen-dot.active {
    border-color: var(--ink);
    transform: scale(1.16);
  }
  .draw-stats {
    font-size: 11.6px;
    line-height: 1.45;
    color: #1E3A8A;
    margin-bottom: 7px;
  }
  /* Capas / Toggles */
  .toggles {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px 8px;
    font-size: 11.5px;
    color: var(--ink-mid);
  }
  .toggles label {
    display: flex;
    align-items: center;
    gap: 5px;
    cursor: pointer;
  }
  /* Métricas */
  .metrics-card {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 8px 10px;
    margin-top: 8px;
    font-size: 11.5px;
  }
  .metric-line {
    display: flex;
    justify-content: space-between;
    padding: 3px 0;
    border-bottom: 1px dotted #E2DAC7;
  }
  .metric-line:last-child { border-bottom: none; }
  .footer-credit {
    margin-top: auto;
    padding-top: 10px;
    font-size: 10.5px;
    color: var(--ink-sub);
    border-top: 1px dashed var(--border);
    line-height: 1.4;
  }
  /* Área del lienzo */
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    background: var(--paper);
    overflow: hidden;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    touch-action: none;
  }
  .hud-top {
    position: absolute;
    top: 14px;
    left: 16px;
    right: 16px;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    pointer-events: none;
  }
  .pill {
    pointer-events: auto;
    background: rgba(251, 249, 242, 0.94);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 12px;
    color: var(--ink-mid);
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
  }
  .zoom-controls {
    pointer-events: auto;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .zoom-btn {
    width: 34px;
    height: 34px;
    border-radius: 7px;
    border: 1px solid var(--border);
    background: rgba(251, 249, 242, 0.96);
    color: var(--ink);
    font-size: 17px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
  }
  .zoom-btn:hover { background: #EFEAD9; }
  .hud-bottom {
    position: absolute;
    bottom: 14px;
    left: 16px;
    right: 16px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    pointer-events: none;
  }
  .scale-bar {
    background: rgba(251, 249, 242, 0.92);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 11px;
    color: var(--ink);
  }
  .scale-line {
    height: 6px;
    border-left: 2px solid var(--ink);
    border-right: 2px solid var(--ink);
    border-bottom: 2px solid var(--ink);
    margin-top: 3px;
  }
  @media (max-width: 860px) {
    .app { grid-template-columns: 1fr; grid-template-rows: 52vh 48vh; }
    .sidebar { order: 2; border-right: none; border-top: 1.5px solid var(--border); }
    .stage { order: 1; }
  }
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="kicker">#30DayMapChallenge 2026 · Día 30: Pen &amp; paper</div>
    <h1>Si el Metro del mundo pasara por la CDMX</h1>
    <p class="subtitle">
      Compara a <b>escala métrica exacta 1:1</b> (sin distorsión de Mercator) diez grandes redes de metro sobre el Valle de México, o <b>dibuja tu propia línea a mano</b>.
    </p>

    <div class="section-title"><span>Modo de interacción</span></div>
    <div class="mode-tabs">
      <button class="mode-btn active" id="modeMove" title="Arrastra la red extranjera sobre el Valle de México">✋ Mover red</button>
      <button class="mode-btn" id="modePan" title="Navega por el mapa del Centro de México">🗺️ Explorar</button>
      <button class="mode-btn draw-mode" id="modeDraw" title="Traza tu propia línea de metro a mano alzada">✏️ Dibujar</button>
    </div>

    <div id="drawPanel" class="draw-box" style="display:none;">
      <div style="font-weight:700; font-size:12px; color:#1E3A8A;">✏️ Modo Pen &amp; Paper — Traza tu propia línea</div>
      <div style="font-size:11px; color:#334155; margin-top:2px;">Arrastra sobre el mapa para dibujar una nueva línea de metro a mano alzada.</div>
      <div class="pen-colors" id="penColors"></div>
      <div class="draw-stats" id="drawStats">Aún no has trazado ninguna línea. ¡Dibuja una ruta sobre la CDMX!</div>
      <div class="btn-row">
        <button class="small-btn" id="btnUndoLine">↩ Deshacer</button>
        <button class="small-btn" id="btnClearLines">🗑 Borrar trazos</button>
        <button class="small-btn" id="btnExportPng">📷 Guardar PNG</button>
      </div>
    </div>

    <div class="section-title">
      <span>10 Metros del mundo (1:1)</span>
      <button class="small-btn" id="btnClearCities" style="padding:2px 6px; font-size:10px;">Limpiar</button>
    </div>
    <div class="city-grid" id="cityGrid"></div>

    <div class="control-box">
      <div class="slider-row">
        <span><b>Rotar red:</b> <span id="rotVal">0°</span></span>
        <input type="range" id="rotSlider" min="-180" max="180" value="0" step="1" />
      </div>
      <div class="btn-row">
        <button class="small-btn" id="btnResetOverlay">🎯 Alinear al Zócalo</button>
        <button class="small-btn" id="btnExportPng2">📷 Exportar PNG</button>
      </div>
    </div>

    <div class="section-title"><span>Capas y estilo de cuaderno</span></div>
    <div class="toggles">
      <label><input type="checkbox" id="chkSketch" checked /> Trazo a mano</label>
      <label><input type="checkbox" id="chkCdmx" checked /> Metro CDMX</label>
      <label><input type="checkbox" id="chkStations" /> Estaciones</label>
      <label><input type="checkbox" id="chkRings" checked /> Anillos km</label>
      <label><input type="checkbox" id="chkUrban" checked /> Mancha urbana</label>
      <label><input type="checkbox" id="chkLandmarks" checked /> Ciudades ref.</label>
    </div>

    <div class="section-title"><span>Comparativa activa vs. CDMX (226.5 km)</span></div>
    <div class="metrics-card" id="metricsCard"></div>

    <div class="footer-credit">
      <b>Datos:</b> OpenStreetMap (Overpass API) · Proyección Azimutal Equidistante 1:1 centrada en el Zócalo.<br />
      <b>Autor:</b> Fernando Dorantes Nieto (@FerDoranNie)
    </div>
  </aside>

  <main class="stage">
    <canvas id="mapCanvas"></canvas>
    <div class="hud-top">
      <div class="pill" id="statusPill">
        <b>✋ Modo Mover red:</b> arrastra sobre el mapa para desplazar el metro seleccionado sobre la CDMX · Rueda para zoom.
      </div>
      <div class="zoom-controls">
        <button class="zoom-btn" id="btnZoomIn" title="Acercar">+</button>
        <button class="zoom-btn" id="btnZoomOut" title="Alejar">−</button>
        <button class="zoom-btn" id="btnResetView" title="Restablecer vista" style="font-size:13px;">⌂</button>
      </div>
    </div>
    <div class="hud-bottom">
      <div class="scale-bar">
        <span id="scaleLabel">20 km</span>
        <div class="scale-line" id="scaleLine" style="width:120px;"></div>
      </div>
      <div class="pill" id="cursorCoords" style="font-variant-numeric: tabular-nums;">
        Zócalo: 0.0 km
      </div>
    </div>
  </main>
</div>

<script>
const DATA = __DATA_JSON__;

const CDMX = DATA.cities.find(c => c.slug === "cdmx");
const WORLD = DATA.cities
  .filter(c => c.slug !== "cdmx")
  .sort((a, b) => b.official_km - a.official_km);

const PEN_PALETTE = ["#1D4ED8", "#0F766E", "#BE123C", "#7C3AED", "#B45309", "#15803D"];

const state = {
  mode: "move", // "move" | "pan" | "draw"
  activeSlugs: new Set(["shanghai"]),
  overlayDx: 0, // metros respecto al Zócalo
  overlayDy: 0,
  overlayRotDeg: 0,
  // Cámara (en metros del plano AEQD centrado en el Zócalo)
  camX: 0,
  camY: 0,
  metersPerPx: 145,
  // Capas
  sketch: true,
  showCdmx: true,
  showStations: false,
  showRings: true,
  showUrban: true,
  showLandmarks: true,
  // Dibujo a mano
  penColor: PEN_PALETTE[0],
  drawnLines: [], // [{color, pts: [[x,y], ...], km, stations}]
  currentStroke: null,
  // Dragging
  dragging: false,
  lastPx: 0,
  lastPy: 0,
};

const canvas = document.getElementById("mapCanvas");
const ctx = canvas.getContext("2d");

function resizeCanvas() {
  const rect = canvas.parentElement.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  render();
}

function worldToScreen(wx, wy) {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  return [
    w / 2 + (wx - state.camX) / state.metersPerPx,
    h / 2 - (wy - state.camY) / state.metersPerPx,
  ];
}

function screenToWorld(sx, sy) {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  return [
    state.camX + (sx - w / 2) * state.metersPerPx,
    state.camY - (sy - h / 2) * state.metersPerPx,
  ];
}

// Micro-ruido determinista para estética Pen & Paper sin parpadeo
function hashNoise(i, j) {
  const s = Math.sin(i * 12.9898 + j * 78.233) * 43758.5453;
  return (s - Math.floor(s)) - 0.5;
}

function transformOverlayPt(x, y) {
  const rad = (state.overlayRotDeg * Math.PI) / 180;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [
    x * c - y * s + state.overlayDx,
    x * s + y * c + state.overlayDy,
  ];
}

function drawPolygonList(polys, fill, stroke, lineWidth, dash = []) {
  ctx.save();
  ctx.fillStyle = fill;
  ctx.strokeStyle = stroke;
  ctx.lineWidth = lineWidth;
  ctx.setLineDash(dash);
  for (const poly of polys) {
    if (poly.length < 3) continue;
    ctx.beginPath();
    for (let i = 0; i < poly.length; i++) {
      const [sx, sy] = worldToScreen(poly[i][0], poly[i][1]);
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.closePath();
    if (fill !== "none") ctx.fill();
    if (stroke !== "none") ctx.stroke();
  }
  ctx.restore();
}

function drawMetroNetwork(city, isOverlay, colorOverride = null, lw = 2.0, alpha = 0.92) {
  ctx.save();
  ctx.strokeStyle = colorOverride || city.color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.globalAlpha = alpha;

  const jitterPx = state.sketch ? 1.05 : 0;
  const passes = state.sketch ? 2 : 1;

  for (let pass = 0; pass < passes; pass++) {
    ctx.globalAlpha = pass === 0 ? alpha : alpha * 0.35;
    ctx.lineWidth = pass === 0 ? lw : lw * 0.75;
    ctx.beginPath();
    for (let li = 0; li < city.lines.length; li++) {
      const line = city.lines[li];
      for (let pi = 0; pi < line.length; pi++) {
        let wx = line[pi][0];
        let wy = line[pi][1];
        if (isOverlay) {
          [wx, wy] = transformOverlayPt(wx, wy);
        }
        let [sx, sy] = worldToScreen(wx, wy);
        if (jitterPx > 0 && pi > 0 && pi < line.length - 1) {
          sx += hashNoise(li * 13 + pass * 7, pi) * jitterPx * 2;
          sy += hashNoise(li * 29 + pass * 11, pi + 3) * jitterPx * 2;
        }
        if (pi === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
    }
    ctx.stroke();
  }

  if (state.showStations) {
    ctx.globalAlpha = 0.92;
    ctx.fillStyle = "#FBF9F2";
    ctx.strokeStyle = colorOverride || city.color;
    ctx.lineWidth = 1.2;
    const r = Math.max(1.8, Math.min(3.4, 280 / state.metersPerPx));
    for (const st of city.stations) {
      let wx = st[0], wy = st[1];
      if (isOverlay) [wx, wy] = transformOverlayPt(wx, wy);
      const [sx, sy] = worldToScreen(wx, wy);
      ctx.beginPath();
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
  }
  ctx.restore();
}

function drawPaperGrid() {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  ctx.fillStyle = "#F7F4EB";
  ctx.fillRect(0, 0, w, h);

  // Paso de retícula adaptable (5 km, 10 km, 20 km)
  let stepM = 10000;
  if (state.metersPerPx < 60) stepM = 5000;
  else if (state.metersPerPx > 220) stepM = 20000;

  const [xMin, yMax] = screenToWorld(0, 0);
  const [xMax, yMin] = screenToWorld(w, h);

  const gx0 = Math.floor(xMin / stepM) * stepM;
  const gy0 = Math.floor(yMin / stepM) * stepM;

  ctx.save();
  ctx.strokeStyle = "#E4DEC9";
  ctx.lineWidth = 0.85;
  ctx.beginPath();
  for (let x = gx0; x <= xMax; x += stepM) {
    const [sx] = worldToScreen(x, 0);
    ctx.moveTo(sx, 0);
    ctx.lineTo(sx, h);
  }
  for (let y = gy0; y <= yMax; y += stepM) {
    const [, sy] = worldToScreen(0, y);
    ctx.moveTo(0, sy);
    ctx.lineTo(w, sy);
  }
  ctx.stroke();
  ctx.restore();
}

function drawRings() {
  if (!state.showRings) return;
  const [zx, zy] = worldToScreen(0, 0);
  ctx.save();
  ctx.strokeStyle = "#94A3B8";
  ctx.fillStyle = "#64748B";
  ctx.font = "600 11px -apple-system, sans-serif";
  ctx.setLineDash([5, 5]);
  for (const rKm of [10, 25, 50, 75]) {
    const rPx = (rKm * 1000) / state.metersPerPx;
    if (rPx < 20) continue;
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    ctx.arc(zx, zy, rPx, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillText(`${rKm} km`, zx + rPx * 0.707 + 4, zy - rPx * 0.707 - 3);
  }
  ctx.restore();
}

function drawLandmarks() {
  if (!state.showLandmarks) return;
  ctx.save();
  for (const lm of DATA.landmarks) {
    const [sx, sy] = worldToScreen(lm.x, lm.y);
    const isZocalo = lm.name === "Zócalo";
    ctx.fillStyle = isZocalo ? "#0F172A" : (lm.tier === 1 ? "#334155" : "#64748B");
    ctx.beginPath();
    ctx.arc(sx, sy, isZocalo ? 4.5 : (lm.tier === 1 ? 3.5 : 2.3), 0, Math.PI * 2);
    ctx.fill();

    ctx.font = isZocalo
      ? "700 12px Georgia, serif"
      : (lm.tier === 1 ? "700 11.5px -apple-system, sans-serif" : "500 10.5px -apple-system, sans-serif");
    const label = isZocalo ? "Zócalo (0 km)" : (lm.tier === 1 ? `${lm.name} (${lm.dist_km} km)` : lm.name);
    ctx.lineWidth = 3.2;
    ctx.strokeStyle = "rgba(247, 244, 235, 0.92)";
    ctx.strokeText(label, sx + 7, sy + 4);
    ctx.fillText(label, sx + 7, sy + 4);
  }
  ctx.restore();
}

function drawUserLines() {
  const all = [...state.drawnLines];
  if (state.currentStroke) all.push(state.currentStroke);

  for (const stroke of all) {
    if (stroke.pts.length < 2) continue;
    ctx.save();
    // Trazo doble tipo plumón sobre papel
    ctx.strokeStyle = stroke.color;
    ctx.lineWidth = 4.0;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.globalAlpha = 0.92;
    ctx.beginPath();
    for (let i = 0; i < stroke.pts.length; i++) {
      const [sx, sy] = worldToScreen(stroke.pts[i][0], stroke.pts[i][1]);
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.stroke();

    // Estaciones automáticas cada ~1.2 km sobre la línea dibujada
    let acc = 0;
    const spacingM = 1200;
    let nextStation = 0;
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = stroke.color;
    ctx.lineWidth = 1.8;
    for (let i = 0; i < stroke.pts.length; i++) {
      if (i > 0) {
        const dx = stroke.pts[i][0] - stroke.pts[i - 1][0];
        const dy = stroke.pts[i][1] - stroke.pts[i - 1][1];
        acc += Math.hypot(dx, dy);
      }
      if (acc >= nextStation || i === stroke.pts.length - 1) {
        const [sx, sy] = worldToScreen(stroke.pts[i][0], stroke.pts[i][1]);
        ctx.beginPath();
        ctx.arc(sx, sy, 3.3, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        nextStation += spacingM;
      }
    }
    ctx.restore();
  }
}

function updateScaleBar() {
  const targetPx = 120;
  const rawKm = (targetPx * state.metersPerPx) / 1000;
  const niceSteps = [1, 2, 5, 10, 20, 25, 50, 100];
  let best = niceSteps[0];
  for (const s of niceSteps) {
    if (Math.abs(s - rawKm) < Math.abs(best - rawKm)) best = s;
  }
  const px = (best * 1000) / state.metersPerPx;
  document.getElementById("scaleLabel").textContent = `${best} km (escala 1:1)`;
  document.getElementById("scaleLine").style.width = `${Math.max(30, Math.round(px))}px`;
}

function render() {
  drawPaperGrid();
  if (state.showUrban) {
    drawPolygonList(DATA.urban_footprint, "rgba(229, 223, 208, 0.80)", "#CFC7B4", 0.9);
  }
  drawPolygonList(DATA.cdmx_boundary, "none", "#64748B", 1.5, [5, 4]);
  drawRings();

  if (state.showCdmx) {
    drawMetroNetwork(CDMX, false, "#E65100", 2.6, 0.95);
  }

  for (const city of WORLD) {
    if (state.activeSlugs.has(city.slug)) {
      drawMetroNetwork(city, true, city.color, 2.2, 0.90);
    }
  }

  // Marcador del centro de la red superpuesta si está desplazado
  if (state.activeSlugs.size > 0 && (Math.hypot(state.overlayDx, state.overlayDy) > 500)) {
    const [ox, oy] = worldToScreen(state.overlayDx, state.overlayDy);
    ctx.save();
    ctx.strokeStyle = "#0F172A";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(ox - 7, oy); ctx.lineTo(ox + 7, oy);
    ctx.moveTo(ox, oy - 7); ctx.lineTo(ox, oy + 7);
    ctx.stroke();
    ctx.restore();
  }

  drawUserLines();
  drawLandmarks();
  updateScaleBar();
}

function updateMetrics() {
  const card = document.getElementById("metricsCard");
  const active = WORLD.filter(c => state.activeSlugs.has(c.slug));
  if (active.length === 0) {
    card.innerHTML = `<div style="color:#64748B;">Selecciona una o más ciudades arriba para compararlas a escala con el Metro CDMX (226.5 km · 195 est.).</div>`;
    return;
  }
  card.innerHTML = active.map(c => {
    const ratio = (c.official_km / CDMX.official_km).toFixed(2);
    return `
      <div class="metric-line">
        <span><b style="color:${c.color};">● ${c.name}</b> (${c.year})</span>
        <span><b>${c.official_km} km</b> · ${ratio}× CDMX</span>
      </div>
      <div style="font-size:10.5px; color:#64748B; margin-bottom:4px;">
        ${c.official_lines} líneas · ${c.official_stations} est. · radio máx. ${c.metrics.max_radius_km} km · ${c.metrics.span_ew_km}×${c.metrics.span_ns_km} km
      </div>
    `;
  }).join("");
}

function updateDrawStats() {
  const el = document.getElementById("drawStats");
  if (state.drawnLines.length === 0) {
    el.innerHTML = "Aún no has trazado ninguna línea. ¡Dibuja una ruta sobre la CDMX!";
    return;
  }
  const totalKm = state.drawnLines.reduce((acc, l) => acc + l.km, 0);
  const totalEst = state.drawnLines.reduce((acc, l) => acc + l.stations, 0);
  const pctCdmx = ((totalKm / CDMX.official_km) * 100).toFixed(1);
  const pctSh = ((totalKm / 831.0) * 100).toFixed(1);
  el.innerHTML = `
    <b>${state.drawnLines.length} línea(s) dibujada(s):</b> ${totalKm.toFixed(1)} km · ~${totalEst} estaciones<br/>
    Equivale al <b>${pctCdmx}%</b> del Metro CDMX y al <b>${pctSh}%</b> de Shanghái.
  `;
}

function computeLineKm(pts) {
  let m = 0;
  for (let i = 1; i < pts.length; i++) {
    m += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  }
  return m / 1000;
}

// Construir UI de ciudades y colores de pluma
function initUI() {
  const grid = document.getElementById("cityGrid");
  WORLD.forEach(city => {
    const btn = document.createElement("button");
    btn.className = "city-chip" + (state.activeSlugs.has(city.slug) ? " active" : "");
    btn.dataset.slug = city.slug;
    btn.innerHTML = `
      <span class="swatch" style="background:${city.color};"></span>
      <span class="city-chip-text">
        <span class="city-name">${city.name}</span>
        <span class="city-km">${city.official_km} km · r ${city.metrics.max_radius_km} km</span>
      </span>
    `;
    btn.addEventListener("click", () => {
      if (state.activeSlugs.has(city.slug)) state.activeSlugs.delete(city.slug);
      else state.activeSlugs.add(city.slug);
      btn.classList.toggle("active");
      updateMetrics();
      render();
    });
    grid.appendChild(btn);
  });

  const penContainer = document.getElementById("penColors");
  PEN_PALETTE.forEach((col, i) => {
    const dot = document.createElement("div");
    dot.className = "pen-dot" + (i === 0 ? " active" : "");
    dot.style.background = col;
    dot.addEventListener("click", () => {
      document.querySelectorAll(".pen-dot").forEach(d => d.classList.remove("active"));
      dot.classList.add("active");
      state.penColor = col;
    });
    penContainer.appendChild(dot);
  });

  // Modos
  const setMode = (m) => {
    state.mode = m;
    document.getElementById("modeMove").classList.toggle("active", m === "move");
    document.getElementById("modePan").classList.toggle("active", m === "pan");
    document.getElementById("modeDraw").classList.toggle("active", m === "draw");
    document.getElementById("drawPanel").style.display = m === "draw" ? "block" : "none";
    canvas.style.cursor = m === "draw" ? "crosshair" : (m === "move" ? "grab" : "move");
    const pill = document.getElementById("statusPill");
    if (m === "move") pill.innerHTML = "<b>✋ Modo Mover red:</b> arrastra para desplazar el metro extranjero sobre la CDMX · Rueda para zoom.";
    else if (m === "pan") pill.innerHTML = "<b>🗺️ Modo Explorar:</b> arrastra para recorrer el Valle de México y el Altiplano · Rueda para zoom.";
    else pill.innerHTML = "<b>✏️ Modo Pen &amp; Paper:</b> dibuja a mano alzada tu propia línea de metro sobre la CDMX.";
  };
  document.getElementById("modeMove").onclick = () => setMode("move");
  document.getElementById("modePan").onclick = () => setMode("pan");
  document.getElementById("modeDraw").onclick = () => setMode("draw");

  document.getElementById("btnClearCities").onclick = () => {
    state.activeSlugs.clear();
    document.querySelectorAll(".city-chip").forEach(b => b.classList.remove("active"));
    updateMetrics();
    render();
  };

  document.getElementById("rotSlider").oninput = (e) => {
    state.overlayRotDeg = Number(e.target.value);
    document.getElementById("rotVal").textContent = `${state.overlayRotDeg}°`;
    render();
  };

  document.getElementById("btnResetOverlay").onclick = () => {
    state.overlayDx = 0;
    state.overlayDy = 0;
    state.overlayRotDeg = 0;
    document.getElementById("rotSlider").value = 0;
    document.getElementById("rotVal").textContent = "0°";
    render();
  };

  const exportPng = () => {
    const a = document.createElement("a");
    a.download = "day30_pen_and_paper_metro_cdmx.png";
    a.href = canvas.toDataURL("image/png");
    a.click();
  };
  document.getElementById("btnExportPng").onclick = exportPng;
  document.getElementById("btnExportPng2").onclick = exportPng;

  document.getElementById("btnUndoLine").onclick = () => {
    state.drawnLines.pop();
    updateDrawStats();
    render();
  };
  document.getElementById("btnClearLines").onclick = () => {
    state.drawnLines = [];
    updateDrawStats();
    render();
  };

  // Checkboxes
  const bindChk = (id, key) => {
    document.getElementById(id).onchange = (e) => {
      state[key] = e.target.checked;
      render();
    };
  };
  bindChk("chkSketch", "sketch");
  bindChk("chkCdmx", "showCdmx");
  bindChk("chkStations", "showStations");
  bindChk("chkRings", "showRings");
  bindChk("chkUrban", "showUrban");
  bindChk("chkLandmarks", "showLandmarks");

  // Zoom
  document.getElementById("btnZoomIn").onclick = () => { state.metersPerPx = Math.max(15, state.metersPerPx * 0.78); render(); };
  document.getElementById("btnZoomOut").onclick = () => { state.metersPerPx = Math.min(450, state.metersPerPx * 1.28); render(); };
  document.getElementById("btnResetView").onclick = () => { state.camX = 0; state.camY = 0; state.metersPerPx = 145; render(); };

  // Eventos de puntero en canvas
  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    const rect = canvas.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    state.dragging = true;
    state.lastPx = sx;
    state.lastPy = sy;

    if (state.mode === "draw") {
      const [wx, wy] = screenToWorld(sx, sy);
      state.currentStroke = { color: state.penColor, pts: [[wx, wy]], km: 0, stations: 1 };
      render();
    }
  });

  canvas.addEventListener("pointermove", (e) => {
    const rect = canvas.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    const [wx, wy] = screenToWorld(sx, sy);
    const distKm = (Math.hypot(wx, wy) / 1000).toFixed(1);
    document.getElementById("cursorCoords").textContent =
      `Distancia al Zócalo: ${distKm} km (${(wx/1000).toFixed(1)} E, ${(wy/1000).toFixed(1)} N)`;

    if (!state.dragging) return;
    const dxPx = sx - state.lastPx;
    const dyPx = sy - state.lastPy;
    state.lastPx = sx;
    state.lastPy = sy;

    if (state.mode === "move") {
      state.overlayDx += dxPx * state.metersPerPx;
      state.overlayDy -= dyPx * state.metersPerPx;
      render();
    } else if (state.mode === "pan") {
      state.camX -= dxPx * state.metersPerPx;
      state.camY += dyPx * state.metersPerPx;
      render();
    } else if (state.mode === "draw" && state.currentStroke) {
      const pts = state.currentStroke.pts;
      const prev = pts[pts.length - 1];
      if (Math.hypot(wx - prev[0], wy - prev[1]) > state.metersPerPx * 2.5) {
        pts.push([wx, wy]);
        render();
      }
    }
  });

  const endPointer = () => {
    if (state.mode === "draw" && state.currentStroke) {
      const km = computeLineKm(state.currentStroke.pts);
      if (km >= 0.4) {
        state.currentStroke.km = km;
        state.currentStroke.stations = Math.max(2, Math.round(km / 1.2) + 1);
        state.drawnLines.push(state.currentStroke);
        updateDrawStats();
      }
      state.currentStroke = null;
      render();
    }
    state.dragging = false;
  };
  canvas.addEventListener("pointerup", endPointer);
  canvas.addEventListener("pointercancel", endPointer);

  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const factor = e.deltaY > 0 ? 1.12 : 0.89;
    state.metersPerPx = Math.max(15, Math.min(450, state.metersPerPx * factor));
    render();
  }, { passive: false });

  updateMetrics();
  updateDrawStats();
}

window.addEventListener("resize", resizeCanvas);
initUI();
resizeCanvas();
</script>
</body>
</html>
"""


def main() -> None:
    data_str = DATA_PATH.read_text(encoding="utf-8")
    html = HTML_TEMPLATE.replace("__DATA_JSON__", data_str)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Mapa interactivo generado: {OUT_HTML} ({OUT_HTML.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
