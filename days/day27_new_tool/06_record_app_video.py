# -*- coding: utf-8 -*-
"""
#30DayMapChallenge 2026 — Día 27: New tool
Paso 6: Grabación automatizada de video demostrativo (1280x720, MP4 H.264)
mostrando la aplicación WebGL interactiva en docs/day27/index.html.

Salidas:
  - outputs/high_res/day27_new_tool_app_demo.mp4 (H.264 CRF 20)
  - outputs/gallery/day27_new_tool_app_demo.mp4  (H.264 CRF 24 optimizado)
  - data/processed/day27/video_check_*.png       (fotogramas de control)

Autor: Fernando Dorantes Nieto (@FerDoranNie)
Entorno: Anaconda (data_engineering)
"""

from __future__ import annotations

import functools
import http.server
import socketserver
import subprocess
import threading
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = ROOT / "docs"
PROC_DIR = ROOT / "data" / "processed" / "day27"
VIDEO_TMP_DIR = PROC_DIR / "video_raw"
VIDEO_TMP_DIR.mkdir(parents=True, exist_ok=True)

OUT_HIGH = ROOT / "outputs" / "high_res" / "day27_new_tool_app_demo.mp4"
OUT_GALLERY = ROOT / "outputs" / "gallery" / "day27_new_tool_app_demo.mp4"
OUT_HIGH.parent.mkdir(parents=True, exist_ok=True)
OUT_GALLERY.parent.mkdir(parents=True, exist_ok=True)

EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

OVERLAY_SCRIPT = """
(() => {
  if (document.getElementById('demo-cursor')) return;
  const style = document.createElement('style');
  style.textContent = `
    #demo-cursor {
      position: fixed;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      border: 2.5px solid #0F172A;
      background: rgba(251, 191, 36, 0.32);
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.35);
      pointer-events: none;
      transform: translate(-50%, -50%) scale(1);
      transition: transform 0.14s ease, background 0.14s ease;
      z-index: 99999;
      left: -40px;
      top: -40px;
    }
    #demo-cursor::after {
      content: '';
      position: absolute;
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #9B2226;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
    }
    #demo-cursor.clicking {
      transform: translate(-50%, -50%) scale(0.72);
      background: rgba(155, 34, 38, 0.45);
    }
    #demo-caption {
      position: fixed;
      left: 408px;
      bottom: 20px;
      max-width: 780px;
      background: rgba(255, 253, 248, 0.94);
      border: 1px solid #C7BFA9;
      border-left: 4px solid #9B2226;
      border-radius: 9px;
      padding: 9px 14px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 13.5px;
      font-weight: 700;
      color: #0F172A;
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.14);
      z-index: 99998;
      pointer-events: none;
    }
  `;
  document.head.appendChild(style);

  const cur = document.createElement('div');
  cur.id = 'demo-cursor';
  document.body.appendChild(cur);

  const cap = document.createElement('div');
  cap.id = 'demo-caption';
  cap.textContent = 'Cargando explorador WebGL...';
  document.body.appendChild(cap);

  window.addEventListener('mousemove', (e) => {
    cur.style.left = e.clientX + 'px';
    cur.style.top = e.clientY + 'px';
  });
  window.addEventListener('mousedown', () => cur.classList.add('clicking'));
  window.addEventListener('mouseup', () => cur.classList.remove('clicking'));
})();
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_local_server(directory: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def set_caption(page: Page, text: str) -> None:
    page.evaluate(
        "(t) => { const el = document.getElementById('demo-caption'); if (el) el.textContent = t; }",
        text,
    )


def move_and_click(page: Page, selector: str, pause_after: float = 1.0) -> None:
    loc = page.locator(selector).first
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    if box is None:
        raise RuntimeError(f"Elemento sin bounding_box: {selector}")
    cx = box["x"] + box["width"] / 2.0
    cy = box["y"] + box["height"] / 2.0
    page.mouse.move(cx, cy, steps=5)
    page.wait_for_timeout(150)
    page.mouse.down()
    page.wait_for_timeout(100)
    page.mouse.up()
    page.wait_for_timeout(int(pause_after * 1000))


def smooth_hover(page: Page, x: float, y: float, wait_s: float = 1.6) -> None:
    page.mouse.move(x, y, steps=6)
    page.wait_for_timeout(int(wait_s * 1000))


def extract_verification_frames(mp4_path: Path) -> None:
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur = total_frames / fps if fps > 0 else 0.0
    print(f"Video MP4: {total_frames} frames @ {fps:.1f} fps ({dur:.2f}s)", flush=True)

    targets_s = [2.5, 8.5, 19.5, 27.5]
    for i, ts in enumerate(targets_s, start=1):
        frame_idx = min(max(0, int(ts * fps)), max(0, total_frames - 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = cap.read()
        if ok:
            out_img = PROC_DIR / f"video_check_{i}.png"
            cv2.imwrite(str(out_img), frame)
            print(f"  Frame control {i} (t={ts}s): {out_img.name}", flush=True)
    cap.release()


def main() -> None:
    if not EDGE_EXE.exists():
        raise FileNotFoundError(f"No se encontró Edge en {EDGE_EXE}")

    for old in VIDEO_TMP_DIR.glob("*.webm"):
        old.unlink()

    httpd, port = start_local_server(DOCS_DIR)
    url = f"http://127.0.0.1:{port}/day27/"
    print(f"Servidor temporal en {url}", flush=True)

    raw_video_path: Path | None = None
    trim_start_s = 0.0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=str(EDGE_EXE),
                headless=True,
                args=[
                    "--enable-webgl",
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                    "--disable-gpu-sandbox",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 720},
                device_scale_factor=1,
                record_video_dir=str(VIDEO_TMP_DIR),
                record_video_size={"width": 1280, "height": 720},
            )
            t_record_start = time.time()
            page = context.new_page()
            print("Abriendo página...", flush=True)
            page.goto(url, wait_until="load", timeout=60000)

            # Esperar a que cargue data.js y desaparezca el badge de carga
            page.wait_for_function(
                "() => { const b = document.getElementById('loading-badge'); return b && b.style.display === 'none'; }",
                timeout=30000,
            )
            page.wait_for_timeout(2000)
            page.evaluate(OVERLAY_SCRIPT)
            trim_start_s = max(0.0, time.time() - t_record_start - 0.3)

            # --- Escena 1: Vista global inicial + tooltip ---
            print("Escena 1/6...", flush=True)
            set_caption(
                page,
                "1/6 · 3,570 M de registros de GBIF en 224,691 hexágonos H3 (WebGL sin servidor)",
            )
            smooth_hover(page, 640, 300, wait_s=1.8)
            smooth_hover(page, 855, 250, wait_s=2.0)

            # --- Escena 2: Sesgo Ornitológico (% Aves) ---
            print("Escena 2/6...", flush=True)
            set_caption(
                page,
                "2/6 · Cambio instantáneo en GPU: Sesgo ornitológico (% de registros que son Aves)",
            )
            move_and_click(page, '[data-mode="birds"]', pause_after=1.4)
            smooth_hover(page, 620, 315, wait_s=2.4)

            # --- Escena 3: Grupo Dominante y Densidad ---
            print("Escena 3/6...", flush=True)
            set_caption(
                page,
                "3/6 · Grupo taxonómico dominante y mapa global de densidad (escala log₁₀)",
            )
            move_and_click(page, '[data-mode="dominant"]', pause_after=2.3)
            move_and_click(page, '[data-mode="density"]', pause_after=2.4)

            # --- Escena 4: Regreso a Museos vs. Ciudadana + Filtros ---
            print("Escena 4/6...", flush=True)
            set_caption(
                page,
                "4/6 · Filtros en vivo en el navegador: Solo Tierra y celdas con ≥ 250 registros",
            )
            move_and_click(page, '[data-mode="epistemic"]', pause_after=1.1)
            move_and_click(page, '[data-domain="land"]', pause_after=1.5)
            move_and_click(page, '[data-min="250"]', pause_after=2.2)

            # --- Escena 5: Relieve 3D + México + Amazonas ---
            print("Escena 5/6...", flush=True)
            set_caption(
                page,
                "5/6 · Relieve 3D por densidad y exploración regional: México y Amazonas",
            )
            move_and_click(page, '[data-domain="all"]', pause_after=0.8)
            move_and_click(page, '[data-min="1"]', pause_after=0.9)
            move_and_click(page, "#toggle-3d", pause_after=1.4)
            move_and_click(page, 'button:has-text("México")', pause_after=2.0)
            smooth_hover(page, 835, 355, wait_s=2.3)

            move_and_click(page, 'button:has-text("Amazonas")', pause_after=2.0)
            smooth_hover(page, 835, 350, wait_s=2.3)

            # --- Escena 6: Europa y cierre global ---
            print("Escena 6/6...", flush=True)
            set_caption(
                page,
                "6/6 · 100% estático en GitHub Pages · ferdorannie.github.io/Repo30DayMapChallenge2026/day27/",
            )
            move_and_click(page, 'button:has-text("Europa")', pause_after=1.9)
            smooth_hover(page, 825, 345, wait_s=1.8)
            move_and_click(page, "#toggle-3d", pause_after=0.9)
            move_and_click(page, 'button:has-text("Mundo")', pause_after=2.2)

            print("Cerrando contexto y guardando .webm...", flush=True)
            raw_video_path = Path(page.video.path())
            context.close()
            browser.close()
    finally:
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    if raw_video_path is None or not raw_video_path.exists():
        raise RuntimeError("No se generó el archivo .webm de Playwright")

    print(
        f"Grabación cruda: {raw_video_path.name} ({raw_video_path.stat().st_size / 1e6:.2f} MB) | "
        f"recorte inicial: {trim_start_s:.2f}s",
        flush=True,
    )

    # Normalizar duración final a ~40s compensando lentitud de SwiftShader CPU
    active_wall_s = max(1.0, (time.time() - t_record_start) - trim_start_s)
    pts_scale = min(1.0, 40.0 / active_wall_s)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    for label, out_mp4, crf in [
        ("high_res", OUT_HIGH, "21"),
        ("gallery", OUT_GALLERY, "25"),
    ]:
        cmd = [
            ffmpeg, "-y",
            "-ss", f"{trim_start_s:.2f}",
            "-i", str(raw_video_path),
            "-vf", f"setpts={pts_scale:.4f}*PTS",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", crf,
            "-pix_fmt", "yuv420p",
            "-r", "30",
            "-an",
            "-movflags", "+faststart",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        print(f"  [OK] {label:8s}: {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)

    extract_verification_frames(OUT_GALLERY)


if __name__ == "__main__":
    main()
