# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Paso 4: Construcción del visor WebGL público 100% estático (sin backend)
con MapLibre GL JS + Deck.gl (H3HexagonLayer) para GitHub Pages.

Salidas:
  - docs/day27/data.js
  - docs/day27/index.html
  - docs/index.html (actualizado con tarjeta del Día 27)

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT / "data" / "processed" / "day27"
PARQUET_PATH = PROC_DIR / "gbif_h4_global.parquet"
STATS_PATH = PROC_DIR / "summary_stats.json"

DOCS_DIR = ROOT / "docs"
DAY27_DOCS = DOCS_DIR / "day27"
DAY27_DOCS.mkdir(parents=True, exist_ok=True)

OUT_DATA = DAY27_DOCS / "data.js"
OLD_DATA_JSON = DAY27_DOCS / "data.json"
OUT_HTML = DAY27_DOCS / "index.html"
OUT_INDEX = DOCS_DIR / "index.html"

DOM_GROUPS = ["Aves", "Plantas", "Insectos", "Hongos", "Otros animales", "Otros/Microb."]
DOM_MAP = {name: i for i, name in enumerate(DOM_GROUPS)}


def build_data_json(stats: dict) -> dict:
    con = duckdb.connect()
    df = con.execute(f"""
        SELECT
            h4_hex,
            total_n,
            CAST(ROUND(pct_human) AS INTEGER) AS ph,
            CAST(ROUND(pct_specimen) AS INTEGER) AS ps,
            CAST(ROUND(pct_machine) AS INTEGER) AS pm,
            CAST(ROUND(pct_aves) AS INTEGER) AS pa,
            CAST(ROUND(pct_plantae) AS INTEGER) AS pp,
            CAST(ROUND(pct_insecta) AS INTEGER) AS pi,
            CAST(ROUND(pct_fungi) AS INTEGER) AS pf,
            dom_group,
            CASE WHEN is_land THEN 1 ELSE 0 END AS land_bit,
            macro_region
        FROM read_parquet('{PARQUET_PATH.as_posix()}')
        ORDER BY total_n DESC
    """).df()

    regions = sorted(df["macro_region"].unique().tolist())
    reg_map = {r: i for i, r in enumerate(regions)}

    rows = [
        [
            h,
            int(tn),
            int(ph),
            int(ps),
            int(pm),
            int(pa),
            int(pp),
            int(pi),
            int(pf),
            DOM_MAP.get(dg, 5),
            int(lb),
            reg_map[mr],
        ]
        for h, tn, ph, ps, pm, pa, pp, pi, pf, dg, lb, mr in zip(
            df["h4_hex"],
            df["total_n"],
            df["ph"],
            df["ps"],
            df["pm"],
            df["pa"],
            df["pp"],
            df["pi"],
            df["pf"],
            df["dom_group"],
            df["land_bit"],
            df["macro_region"],
        )
    ]

    g = stats["global"]
    payload = {
        "meta": {
            "total_occurrences": int(g["total_n"]),
            "hex_cells": int(g["hex_cells"]),
            "hex_land": int(g["hex_land"]),
            "hex_ocean": int(g["hex_ocean"]),
            "pct_human": float(g["pct_human"]),
            "pct_specimen": float(g["pct_specimen"]),
            "pct_machine": float(g["pct_machine"]),
            "pct_aves": float(g["pct_aves"]),
            "pct_aves_of_human": float(g["pct_aves_of_human"]),
            "pct_nonaves_of_preserved": float(g["pct_nonaves_of_preserved"]),
            "dom_groups": DOM_GROUPS,
            "regions": regions,
            "has_lonboard": (DAY27_DOCS / "lonboard.html").exists(),
        },
        "rows": rows,
    }
    if OLD_DATA_JSON.exists():
        OLD_DATA_JSON.unlink()
    json_str = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    OUT_DATA.write_text(f"window.GBIF_DAY27_DATA={json_str};", encoding="utf-8")
    print(f"data.js escrito: {OUT_DATA} ({OUT_DATA.stat().st_size / 1e6:.2f} MB, {len(rows):,} hexágonos)")
    return payload["meta"]


def build_day27_html(meta: dict) -> None:
    lonboard_btn = (
        '<a class="link-pill" href="./lonboard.html" target="_blank">Abrir versión nativa Lonboard</a>'
        if meta["has_lonboard"]
        else ""
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Los Dos Mapas de la Vida (GBIF 3,570M) | #30DayMapChallenge 2026 - Día 27</title>
  <link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
  <script src="https://unpkg.com/h3-js@4.1.0/dist/h3-js.umd.js"></script>
  <script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
  <script src="https://unpkg.com/deck.gl@9.0.38/dist.min.js"></script>
  <script src="./data.js"></script>
  <style>
    :root {{
      --bg-paper: #F7F4EB;
      --bg-card: #FFFDF8;
      --border: #D6CFC0;
      --ink: #0F172A;
      --muted: #475569;
      --accent: #9B2226;
      --blue: #0284C7;
      --violet: #7C3AED;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg-paper);
      color: var(--ink);
      height: 100vh;
      overflow: hidden;
      display: flex;
    }}
    #sidebar {{
      width: 390px;
      min-width: 330px;
      height: 100vh;
      background: var(--bg-paper);
      border-right: 1px solid var(--border);
      overflow-y: auto;
      padding: 16px 18px 22px;
      z-index: 20;
      transition: transform 0.25s ease;
    }}
    #map-wrap {{
      position: relative;
      flex: 1;
      height: 100vh;
      background: #DCE6F2;
    }}
    #map {{
      position: absolute;
      inset: 0;
    }}
    .badge {{
      display: inline-block;
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: var(--accent);
      background: #FDE8EC;
      border: 1px solid #F5C2CE;
      border-radius: 999px;
      padding: 3px 10px;
      margin-bottom: 8px;
    }}
    h1 {{
      font-family: Georgia, "Times New Roman", serif;
      font-size: 20px;
      line-height: 1.18;
      font-weight: 700;
      margin-bottom: 6px;
    }}
    .subtitle {{
      font-size: 12.5px;
      line-height: 1.45;
      color: var(--muted);
      margin-bottom: 12px;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 12px;
    }}
    .kpi {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 8px 10px;
    }}
    .kpi-val {{ font-size: 16px; font-weight: 800; color: var(--ink); }}
    .kpi-lbl {{ font-size: 11px; color: var(--muted); line-height: 1.25; }}
    .section {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 11px 12px;
      margin-bottom: 10px;
    }}
    .section-title {{
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin-bottom: 8px;
    }}
    .btn-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 6px;
    }}
    .mode-btn, .pill-btn {{
      border: 1px solid #C6BEAE;
      background: #FAF7F0;
      color: var(--ink);
      border-radius: 7px;
      padding: 7px 8px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      text-align: left;
      transition: all 0.14s;
    }}
    .mode-btn:hover, .pill-btn:hover {{ background: #EDE7D9; }}
    .mode-btn.active {{
      background: #0F172A;
      color: #FFFDF8;
      border-color: #0F172A;
    }}
    .pill-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .pill-btn {{ text-align: center; padding: 5px 9px; font-size: 11.5px; }}
    .pill-btn.active {{
      background: var(--blue);
      color: #FFFFFF;
      border-color: var(--blue);
    }}
    .toggle-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 8px;
      font-size: 12.5px;
      font-weight: 600;
    }}
    .legend-bar {{
      height: 10px;
      border-radius: 999px;
      margin: 6px 0 4px;
      border: 1px solid rgba(15,23,42,0.12);
    }}
    .legend-labels {{
      display: flex;
      justify-content: space-between;
      font-size: 10.5px;
      color: var(--muted);
    }}
    .legend-cats {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 5px 8px;
      font-size: 11.5px;
    }}
    .cat-item {{ display: flex; align-items: center; gap: 6px; }}
    .cat-dot {{ width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0; }}
    .links {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }}
    .link-pill {{
      display: inline-block;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--accent);
      text-decoration: none;
      border: 1px solid #E2B8C0;
      background: #FFF5F7;
      padding: 5px 9px;
      border-radius: 7px;
    }}
    .link-pill:hover {{ background: #FDE8EC; }}
    #loading-badge {{
      position: absolute;
      top: 14px;
      left: 14px;
      z-index: 15;
      background: rgba(255, 253, 248, 0.94);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 12px;
      font-size: 12.5px;
      font-weight: 600;
      box-shadow: 0 4px 14px rgba(15,23,42,0.08);
    }}
    #tooltip {{
      position: absolute;
      pointer-events: none;
      display: none;
      z-index: 30;
      background: rgba(15, 23, 42, 0.94);
      color: #F8FAFC;
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 12px;
      line-height: 1.4;
      max-width: 280px;
      box-shadow: 0 8px 24px rgba(15,23,42,0.28);
    }}
    #tooltip .tt-h3 {{ font-family: monospace; font-size: 11px; color: #94A3B8; }}
    #tooltip .tt-n {{ font-size: 15px; font-weight: 800; margin: 2px 0 6px; color: #FDE68A; }}
    #tooltip .tt-grid {{ display: grid; grid-template-columns: 1fr auto; gap: 2px 10px; }}
    #toggle-sidebar {{
      display: none;
      position: absolute;
      top: 14px;
      right: 14px;
      z-index: 25;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 11px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }}
    @media (max-width: 820px) {{
      #sidebar {{
        position: absolute;
        left: 0; top: 0; bottom: 0;
        width: 88vw; max-width: 360px;
      }}
      #sidebar.collapsed {{ transform: translateX(-105%); }}
      #toggle-sidebar {{ display: block; }}
    }}
  </style>
</head>
<body>
  <aside id="sidebar">
    <div class="badge">#30DayMapChallenge 2026 · Día 27 · New tool</div>
    <h1>Los Dos Mapas de la Vida</h1>
    <p class="subtitle">
      Explorador WebGL sin servidor sobre <strong>{meta['total_occurrences']:,}</strong> registros de biodiversidad de GBIF (2026-09), agregados desde 169.5 GB en S3 con <strong>DuckDB</strong> a <strong>{meta['hex_cells']:,}</strong> hexágonos H3 (res. 4).
    </p>

    <div class="kpis">
      <div class="kpi">
        <div class="kpi-val">{meta['pct_human']:.1f}%</div>
        <div class="kpi-lbl">Observación humana<br>({meta['pct_aves_of_human']:.1f}% son Aves)</div>
      </div>
      <div class="kpi">
        <div class="kpi-val">{meta['pct_specimen']:.1f}%</div>
        <div class="kpi-lbl">Especímenes de museo<br>({meta['pct_nonaves_of_preserved']:.1f}% no son Aves)</div>
      </div>
    </div>

    <div class="section">
      <div class="section-title">1. Capa Cartográfica (GPU)</div>
      <div class="btn-grid">
        <button class="mode-btn active" data-mode="epistemic">Museos vs. Ciudadana</button>
        <button class="mode-btn" data-mode="birds">Sesgo Ornitológico (%)</button>
        <button class="mode-btn" data-mode="dominant">Grupo Dominante</button>
        <button class="mode-btn" data-mode="density">Densidad (log₁₀)</button>
      </div>
      <div id="legend-box" style="margin-top:10px;"></div>
    </div>

    <div class="section">
      <div class="section-title">2. Filtros Instantáneos</div>
      <div style="font-size:11.5px;color:var(--muted);margin-bottom:5px;">Dominio geográfico (<span id="shown-count">...</span> hexágonos)</div>
      <div class="pill-row" id="domain-pills">
        <button class="pill-btn active" data-domain="all">Todo</button>
        <button class="pill-btn" data-domain="land">Solo Tierra</button>
        <button class="pill-btn" data-domain="ocean">Solo Océano</button>
      </div>
      <div style="font-size:11.5px;color:var(--muted);margin:9px 0 5px;">Mínimo de registros por hexágono</div>
      <div class="pill-row" id="min-pills">
        <button class="pill-btn active" data-min="1">≥ 1</button>
        <button class="pill-btn" data-min="25">≥ 25</button>
        <button class="pill-btn" data-min="250">≥ 250</button>
        <button class="pill-btn" data-min="2500">≥ 2,500</button>
      </div>
      <div class="toggle-row">
        <span>Relieve 3D por densidad (log₁₀)</span>
        <input type="checkbox" id="toggle-3d" style="width:17px;height:17px;cursor:pointer;" />
      </div>
    </div>

    <div class="section">
      <div class="section-title">3. Escalas Regionales</div>
      <div class="pill-row" id="view-pills">
        <button class="pill-btn" data-lon="-15" data-lat="18" data-zoom="1.5">Mundo</button>
        <button class="pill-btn" data-lon="-101" data-lat="22" data-zoom="4.2">México</button>
        <button class="pill-btn" data-lon="-62" data-lat="-6" data-zoom="3.4">Amazonas</button>
        <button class="pill-btn" data-lon="10" data-lat="50" data-zoom="3.7">Europa</button>
        <button class="pill-btn" data-lon="22" data-lat="-1" data-zoom="3.6">África Central</button>
        <button class="pill-btn" data-lon="-150" data-lat="5" data-zoom="2.2">Pacífico</button>
      </div>
    </div>

    <div class="section" style="font-size:11.5px;color:var(--muted);line-height:1.45;">
      <strong>Arquitectura sin backend:</strong> DuckDB procesó 122 particiones Parquet remotas en Source Cooperative mediante <em>projection pushdown</em>; el navegador renderiza los hexágonos H3 en WebGL con MapLibre GL + Deck.gl.
      <div class="links">
        {lonboard_btn}
        <a class="link-pill" href="../">Galería interactiva</a>
        <a class="link-pill" href="https://github.com/FerDoranNie/Repo30DayMapChallenge2026" target="_blank">Código fuente</a>
      </div>
    </div>
  </aside>

  <main id="map-wrap">
    <button id="toggle-sidebar">Controles</button>
    <div id="loading-badge">Cargando {meta['hex_cells']:,} hexágonos H3...</div>
    <div id="map"></div>
    <div id="tooltip"></div>
  </main>

  <script>
    const DOM_COLORS = [
      [225, 29, 72],   // Aves
      [21, 128, 61],   // Plantas
      [217, 119, 6],   // Insectos
      [126, 34, 206],  // Hongos
      [2, 132, 199],   // Otros animales / marinos
      [71, 85, 105]    // Otros / Microb.
    ];

    const LEGENDS = {{
      epistemic: `
        <div class="legend-bar" style="background:linear-gradient(90deg,#9B2226,#EFE6D5,#0284C7);"></div>
        <div class="legend-labels"><span>100% Museos</span><span>Híbrido</span><span>100% C. Ciudadana</span></div>
        <div class="legend-cats" style="margin-top:6px;">
          <div class="cat-item"><span class="cat-dot" style="background:#7C3AED"></span>Sensores / eDNA (≥50%)</div>
        </div>`,
      birds: `
        <div class="legend-bar" style="background:linear-gradient(90deg,#CBD5E1,#F59E0B,#BE123C);"></div>
        <div class="legend-labels"><span>0% Aves</span><span>50%</span><span>100% Aves</span></div>`,
      dominant: `
        <div class="legend-cats">
          <div class="cat-item"><span class="cat-dot" style="background:#E11D48"></span>Aves</div>
          <div class="cat-item"><span class="cat-dot" style="background:#15803D"></span>Plantas</div>
          <div class="cat-item"><span class="cat-dot" style="background:#D97706"></span>Insectos</div>
          <div class="cat-item"><span class="cat-dot" style="background:#7E22CE"></span>Hongos</div>
          <div class="cat-item"><span class="cat-dot" style="background:#0284C7"></span>Otros animales</div>
          <div class="cat-item"><span class="cat-dot" style="background:#475569"></span>Otros / Microb.</div>
        </div>`,
      density: `
        <div class="legend-bar" style="background:linear-gradient(90deg,#1E293B,#0D9488,#FACC15);"></div>
        <div class="legend-labels"><span>1 reg.</span><span>1,000</span><span>1M+ reg.</span></div>`
    }};

    let allRows = [];
    let meta = {{}};
    let currentMode = 'epistemic';
    let currentDomain = 'all';
    let currentMin = 1;
    let is3D = false;

    function lerp(a, b, t) {{ return Math.round(a + (b - a) * t); }}
    function lerpRGB(c1, c2, t) {{
      return [lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t)];
    }}

    function rowColor(r) {{
      const n = r[1], ph = r[2], ps = r[3], pm = r[4], pa = r[5], dom = r[9];
      const alpha = Math.min(235, Math.max(125, Math.round(115 + 22 * Math.log10(Math.max(1, n)))));

      if (currentMode === 'epistemic') {{
        if (pm >= 50 && pm >= ph && pm >= ps) return [124, 58, 237, alpha];
        const denom = ph + ps;
        const t = denom > 0 ? (ph - ps) / denom : 0;
        const mus = [155, 34, 38], mid = [239, 230, 213], cit = [2, 132, 199];
        const rgb = t < 0 ? lerpRGB(mus, mid, t + 1) : lerpRGB(mid, cit, t);
        return [rgb[0], rgb[1], rgb[2], alpha];
      }}
      if (currentMode === 'birds') {{
        const t = Math.min(1, Math.max(0, pa / 100));
        const rgb = t < 0.5
          ? lerpRGB([203, 213, 225], [245, 158, 11], t * 2)
          : lerpRGB([245, 158, 11], [190, 18, 60], (t - 0.5) * 2);
        return [rgb[0], rgb[1], rgb[2], alpha];
      }}
      if (currentMode === 'dominant') {{
        const c = DOM_COLORS[dom] || DOM_COLORS[5];
        return [c[0], c[1], c[2], alpha];
      }}
      // density
      const t = Math.min(1, Math.log10(Math.max(1, n)) / 6.5);
      const rgb = t < 0.5
        ? lerpRGB([30, 41, 59], [13, 148, 136], t * 2)
        : lerpRGB([13, 148, 136], [250, 204, 21], (t - 0.5) * 2);
      return [rgb[0], rgb[1], rgb[2], 215];
    }}

    const map = new maplibregl.Map({{
      container: 'map',
      style: 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json',
      center: [-15, 18],
      zoom: 1.5,
      pitch: 0,
      antialias: true
    }});
    map.addControl(new maplibregl.NavigationControl(), 'top-right');

    const overlay = new deck.MapboxOverlay({{ interleaved: false, layers: [] }});
    map.addControl(overlay);

    const tooltip = document.getElementById('tooltip');
    function updateTooltip(info) {{
      if (!info.object) {{
        tooltip.style.display = 'none';
        return;
      }}
      const r = info.object;
      const domName = meta.dom_groups[r[9]] || 'Otros';
      const regName = meta.regions[r[11]] || '';
      tooltip.style.display = 'block';
      tooltip.style.left = Math.min(window.innerWidth - 295, info.x + 14) + 'px';
      tooltip.style.top = Math.min(window.innerHeight - 210, info.y + 14) + 'px';
      tooltip.innerHTML = `
        <div class="tt-h3">H3 res-4: ${{r[0]}} · ${{regName}}</div>
        <div class="tt-n">${{r[1].toLocaleString('es-MX')}} registros</div>
        <div class="tt-grid">
          <span>Ciencia ciudadana:</span><strong>${{r[2]}}%</strong>
          <span>Museos / especímenes:</span><strong>${{r[3]}}%</strong>
          <span>Sensores / eDNA:</span><strong>${{r[4]}}%</strong>
          <span>Aves:</span><strong>${{r[5]}}%</strong>
          <span>Plantas:</span><strong>${{r[6]}}%</strong>
          <span>Insectos:</span><strong>${{r[7]}}%</strong>
          <span>Grupo dominante:</span><strong>${{domName}}</strong>
        </div>`;
    }}

    function renderLayer() {{
      const filtered = allRows.filter(r => {{
        if (r[1] < currentMin) return false;
        if (currentDomain === 'land' && r[10] !== 1) return false;
        if (currentDomain === 'ocean' && r[10] !== 0) return false;
        return true;
      }});
      document.getElementById('shown-count').textContent = filtered.length.toLocaleString('es-MX');
      document.getElementById('legend-box').innerHTML = LEGENDS[currentMode];

      const layer = new deck.H3HexagonLayer({{
        id: 'gbif-h3-layer',
        data: filtered,
        pickable: true,
        filled: true,
        stroked: false,
        extruded: is3D,
        highPrecision: false,
        elevationScale: is3D ? 42000 : 0,
        getHexagon: d => d[0],
        getFillColor: d => rowColor(d),
        getElevation: d => is3D ? Math.log10(Math.max(1, d[1])) : 0,
        updateTriggers: {{
          getFillColor: [currentMode],
          getElevation: [is3D]
        }},
        onHover: updateTooltip
      }});
      overlay.setProps({{ layers: [layer] }});
    }}

    if (window.GBIF_DAY27_DATA) {{
      meta = window.GBIF_DAY27_DATA.meta;
      allRows = window.GBIF_DAY27_DATA.rows;
      document.getElementById('loading-badge').style.display = 'none';
      renderLayer();
    }} else {{
      document.getElementById('loading-badge').textContent = 'Error cargando ./data.js';
    }}

    document.querySelectorAll('#sidebar .mode-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('#sidebar .mode-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentMode = btn.dataset.mode;
        renderLayer();
      }});
    }});

    document.querySelectorAll('#domain-pills .pill-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('#domain-pills .pill-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentDomain = btn.dataset.domain;
        renderLayer();
      }});
    }});

    document.querySelectorAll('#min-pills .pill-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('#min-pills .pill-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentMin = Number(btn.dataset.min);
        renderLayer();
      }});
    }});

    document.getElementById('toggle-3d').addEventListener('change', e => {{
      is3D = e.target.checked;
      map.easeTo({{ pitch: is3D ? 45 : 0, duration: 500 }});
      renderLayer();
    }});

    document.querySelectorAll('#view-pills .pill-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        map.flyTo({{
          center: [Number(btn.dataset.lon), Number(btn.dataset.lat)],
          zoom: Number(btn.dataset.zoom),
          duration: 900
        }});
      }});
    }});

    document.getElementById('toggle-sidebar').addEventListener('click', () => {{
      document.getElementById('sidebar').classList.toggle('collapsed');
    }});
  </script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Visor WebGL escrito: {OUT_HTML}")


def update_docs_index(meta: dict) -> None:
    text = OUT_INDEX.read_text(encoding="utf-8")
    if 'href="./day27/"' in text:
        print("docs/index.html ya contiene tarjeta del Día 27.")
        return

    card_day27 = f"""    <a class="card" href="./day27/" style="margin-bottom: 16px;">
      <div class="card-day">Día 27 · New tool · DuckDB + MapLibre GL + Deck.gl</div>
      <div class="card-title">Los Dos Mapas de la Vida: 3,570 millones de registros de GBIF</div>
      <div class="card-desc">
        Exploración WebGL sin servidor sobre {meta['hex_cells']:,} hexágonos H3 (res. 4) agregados directamente desde 169.5 GB de Parquet remoto con DuckDB: museos y herbarios frente a ciencia ciudadana, sesgo ornitológico ({meta['pct_aves_of_human']:.1f}% de las observaciones humanas son aves) y relieve 3D.
      </div>
    </a>
"""
    target = '    <a class="card" href="./day19/">'
    assert target in text, "No se encontró marcador de tarjeta del Día 19 en docs/index.html"
    updated = text.replace(target, card_day27 + target, 1)
    OUT_INDEX.write_text(updated, encoding="utf-8")
    print("docs/index.html actualizado con la tarjeta del Día 27.")


def main() -> None:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    meta = build_data_json(stats)
    build_day27_html(meta)
    update_docs_index(meta)


if __name__ == "__main__":
    main()
