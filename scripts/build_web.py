"""Web PWA release build orchestrator for TOP (Flet + Pyodide WASM).

Stages repository `assets/` for `flet build web`, invokes the Flutter/Flet web
build with `--no-cdn` so Pyodide and CanvasKit are self-hosted, applies the
authoritative `assets/manifest.json`, fixes subpath `canvasKitBaseUrl`, and writes
a Cache-First offline service worker into `build/web/flutter_service_worker.js`.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
STAGED_SRC_ASSETS = ROOT / "src" / "assets"
DEFAULT_BUILD_DIR = ROOT / "build" / "web"

PWA_THEME_COLOR = "#0B1A33"
PWA_BACKGROUND_COLOR = "#F6F5F0"
PWA_DESCRIPTION = (
    "TOP — Client-side UNIDO COMFAR III project economic feasibility study web "
    "application powered by Python WebAssembly and IndexedDB."
)

# Relative asset globs/paths to precache eagerly during Service Worker install.
_PRECACHE_EXACT: tuple[str, ...] = (
    "index.html",
    "manifest.json",
    "favicon.png",
    "flutter.js",
    "flutter_bootstrap.js",
    "python.js",
    "python-worker.js",
    "main.dart.js",
    "version.json",
    "assets/app/app.zip",
    "assets/AssetManifest.bin",
    "assets/AssetManifest.bin.json",
    "assets/FontManifest.json",
    "canvaskit/canvaskit.js",
    "canvaskit/canvaskit.wasm",
    "pyodide/pyodide.mjs",
    "pyodide/pyodide.asm.mjs",
    "pyodide/pyodide.asm.wasm",
    "pyodide/python_stdlib.zip",
    "pyodide/pyodide-lock.json",
)
_PRECACHE_DIRS: tuple[str, ...] = ("fonts", "icons", "logo", "splash/img")

_SW_REGISTRATION_SNIPPET = """  <script id="top-pwa-sw-register">
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", function () {
        navigator.serviceWorker
          .register("flutter_service_worker.js")
          .then(function (reg) {
            if (reg && typeof reg.update === "function") {
              reg.update().catch(function () {});
            }
          })
          .catch(function (err) {
            console.warn("TOP PWA service worker registration failed:", err);
          });
      });
    }
  </script>"""


def read_app_version(pyproject_path: Path | None = None) -> str:
    """Read `[project].version` from `pyproject.toml` using stdlib `tomllib`."""
    import tomllib

    path = pyproject_path or (ROOT / "pyproject.toml")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    version = data.get("project", {}).get("version", "1.0.0")
    return str(version)


def collect_precache_paths(web_dir: Path) -> list[str]:
    """Return sorted relative URLs inside `web_dir` to precache in the SW."""
    items: set[str] = {"./"}
    for rel in _PRECACHE_EXACT:
        if (web_dir / rel).is_file():
            items.add(rel)
    for rel_dir in _PRECACHE_DIRS:
        base = web_dir / rel_dir
        if base.is_dir():
            for child in sorted(base.rglob("*")):
                if child.is_file():
                    items.add(child.relative_to(web_dir).as_posix())
    # Include all bundled Python wheel/metadata files in pyodide/ if lightweight
    pyodide_dir = web_dir / "pyodide"
    if pyodide_dir.is_dir():
        for whl in sorted(pyodide_dir.glob("*.whl")):
            items.add(whl.relative_to(web_dir).as_posix())
    return sorted(items)


def compute_cache_version(web_dir: Path, app_version: str) -> str:
    """Compute a deterministic cache tag from key build artifact digests."""
    digest = hashlib.sha256()
    digest.update(app_version.encode("utf-8"))
    for rel in (
        "index.html",
        "manifest.json",
        "main.dart.js",
        "python-worker.js",
        "assets/app/app.zip",
    ):
        target = web_dir / rel
        if target.is_file():
            digest.update(target.read_bytes())
    return f"top-pwa-v{app_version}-{digest.hexdigest()[:8]}"


def build_service_worker_source(web_dir: Path, app_version: str) -> str:
    """Render Cache-First + Network-Fallback PWA Service Worker JS."""
    cache_name = compute_cache_version(web_dir, app_version)
    precache_json = json.dumps(collect_precache_paths(web_dir), indent=2)
    return (
        "'use strict';\n\n"
        f"const CACHE_NAME = {json.dumps(cache_name)};\n"
        f"const PRECACHE_URLS = {precache_json};\n\n"
        "self.addEventListener('install', (event) => {\n"
        "  event.waitUntil(\n"
        "    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS))\n"
        "      .then(() => self.skipWaiting())\n"
        "  );\n"
        "});\n\n"
        "self.addEventListener('activate', (event) => {\n"
        "  event.waitUntil(\n"
        "    caches.keys().then((keys) =>\n"
        "      Promise.all(\n"
        "        keys\n"
        "          .filter((key) => key.startsWith('top-pwa-') && key !== CACHE_NAME)\n"
        "          .map((key) => caches.delete(key))\n"
        "      )\n"
        "    ).then(() => self.clients.claim())\n"
        "  );\n"
        "});\n\n"
        "self.addEventListener('fetch', (event) => {\n"
        "  const req = event.request;\n"
        "  if (req.method !== 'GET') {\n"
        "    return;\n"
        "  }\n"
        "  const url = new URL(req.url);\n"
        "  if (url.origin !== self.location.origin) {\n"
        "    return;\n"
        "  }\n"
        "  if (\n"
        "    req.mode === 'navigate' ||\n"
        "    url.pathname.endsWith('/index.html') ||\n"
        "    url.pathname.endsWith('/')\n"
        "  ) {\n"
        "    event.respondWith(\n"
        "      fetch(req, { cache: 'no-cache' })\n"
        "        .then((response) => {\n"
        "          if (response && response.ok && response.type === 'basic') {\n"
        "            const clone = response.clone();\n"
        "            caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));\n"
        "          }\n"
        "          return response;\n"
        "        })\n"
        "        .catch(() => caches.match(req).then((c) => c || caches.match('index.html')))\n"
        "    );\n"
        "    return;\n"
        "  }\n"
        "  event.respondWith(\n"
        "    caches.match(req, { ignoreSearch: false }).then((cached) => {\n"
        "      if (cached) {\n"
        "        return cached;\n"
        "      }\n"
        "      return fetch(req).then((response) => {\n"
        "        if (response && response.ok && response.type === 'basic') {\n"
        "          const clone = response.clone();\n"
        "          caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));\n"
        "        }\n"
        "        return response;\n"
        "      }).catch(() => {\n"
        "        if (req.mode === 'navigate') {\n"
        "          return caches.match('index.html');\n"
        "        }\n"
        "        return Response.error();\n"
        "      });\n"
        "    })\n"
        "  );\n"
        "});\n"
    )


_DEFAULT_EXPECTED_BYTES = 36 * 1024 * 1024

_WORKER_PROGRESS_MARKER = "/* top-pwa-worker-progress */"
_WORKER_PROGRESS_SNIPPET = """/* top-pwa-worker-progress */
(function () {
  if (typeof BroadcastChannel === "undefined") return;
  var bc;
  try {
    bc = new BroadcastChannel("top-pwa-progress");
  } catch (_err) {
    return;
  }
  function toAbs(url) {
    try {
      return new URL(url, self.location.href).href;
    } catch (_err) {
      return String(url || "");
    }
  }
  function report(url, bytes, done) {
    if (!url) return;
    try {
      bc.postMessage({ url: url, bytes: bytes, done: !!done });
    } catch (_err) {}
  }
  if (typeof PerformanceObserver !== "undefined") {
    try {
      var perfObs = new PerformanceObserver(function (list) {
        var entries = list.getEntries();
        for (var i = 0; i < entries.length; i++) {
          var e = entries[i];
          var sz = e.decodedBodySize || e.encodedBodySize || e.transferSize || 0;
          if (e.name && sz > 0) {
            report(e.name, sz, true);
          }
        }
      });
      perfObs.observe({ type: "resource", buffered: true });
    } catch (_err) {}
  }
  var origFetch = self.fetch;
  if (typeof origFetch === "function") {
    self.fetch = function (input, init) {
      var rawUrl = typeof input === "string" ? input : (input && input.url) || "";
      var absUrl = rawUrl ? toAbs(rawUrl) : "";
      return origFetch.call(self, input, init).then(function (res) {
        if (!res || !res.ok || !res.body || res.type === "opaque" || !absUrl) {
          return res;
        }
        try {
          var clone = res.clone();
          var reader = clone.body.getReader();
          var loaded = 0;
          var lastSent = 0;
          var lastTs = 0;
          (function pump() {
            reader.read().then(function (step) {
              if (step.done) {
                report(absUrl, loaded, true);
                return;
              }
              loaded += step.value.byteLength;
              var now = Date.now();
              if (loaded - lastSent >= 65536 || now - lastTs >= 60) {
                lastSent = loaded;
                lastTs = now;
                report(absUrl, loaded, false);
              }
              pump();
            }).catch(function () {});
          })();
        } catch (_err) {}
        return res;
      });
    };
  }
})();
"""


def _estimate_startup_bytes(web_dir: Path) -> int:
    """Estimate initial startup bytes from the single active runtime set in `web_dir`."""
    startup_paths: list[str] = [
        "flutter_bootstrap.js",
        "python.js",
        "python-worker.js",
        "main.dart.js",
        "manifest.json",
        "assets/AssetManifest.bin",
        "assets/FontManifest.json",
        "pyodide/pyodide.mjs",
        "pyodide/pyodide-lock.json",
        "pyodide/pyodide.asm.mjs",
        "pyodide/pyodide.asm.wasm",
        "pyodide/python_stdlib.zip",
        "assets/app/app.zip",
        "logo/top_wordmark_light.png",
    ]
    chromium_wasm = web_dir / "canvaskit" / "chromium" / "canvaskit.wasm"
    if chromium_wasm.is_file():
        startup_paths.extend(
            ["canvaskit/chromium/canvaskit.js", "canvaskit/chromium/canvaskit.wasm"]
        )
    else:
        startup_paths.extend(["canvaskit/canvaskit.js", "canvaskit/canvaskit.wasm"])

    for asset_fonts_dir in (web_dir / "fonts", web_dir / "assets" / "fonts"):
        if asset_fonts_dir.is_dir():
            for font_file in sorted(asset_fonts_dir.iterdir()):
                if font_file.is_file() and font_file.suffix in (".ttf", ".otf", ".woff2"):
                    startup_paths.append(font_file.relative_to(web_dir).as_posix())

    total = 0
    for rel in startup_paths:
        target = web_dir / rel
        if target.is_file():
            total += target.stat().st_size
    return total if total > 0 else _DEFAULT_EXPECTED_BYTES


def _estimate_canvaskit_delta(web_dir: Path) -> int:
    """Return extra bytes if non-Chromium CanvasKit is larger than Chromium CanvasKit."""
    chr_size = sum(
        (web_dir / rel).stat().st_size
        for rel in ("canvaskit/chromium/canvaskit.js", "canvaskit/chromium/canvaskit.wasm")
        if (web_dir / rel).is_file()
    )
    std_size = sum(
        (web_dir / rel).stat().st_size
        for rel in ("canvaskit/canvaskit.js", "canvaskit/canvaskit.wasm")
        if (web_dir / rel).is_file()
    )
    if chr_size > 0 and std_size > chr_size:
        return std_size - chr_size
    return 0


def patch_python_worker_js(worker_js: str) -> str:
    """Prepend worker fetch/resource progress reporter for `BroadcastChannel`."""
    if _WORKER_PROGRESS_MARKER in worker_js:
        return worker_js
    return f"{_WORKER_PROGRESS_SNIPPET}\n{worker_js}"


def _build_loader_snippets(expected_bytes: int, ck_delta: int = 0) -> tuple[str, str]:
    """Build `<head>` CSS + `<body>` minimal pulsing-logo PWA download loader snippets."""
    head_css = """  <style id="top-loader-style">
    #splash { display: none !important; }
    #top-loader {
      position: fixed;
      inset: 0;
      z-index: 99999;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 20px;
      padding: 24px;
      background: #F6F5F0;
      color: #0C1C3C;
      font-family: system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif;
      text-align: center;
      transition: opacity 0.35s ease, visibility 0.35s ease;
    }
    @media (prefers-color-scheme: dark) {
      #top-loader {
        background: #060E1B;
        color: #EEF4FA;
      }
      #top-loader .top-loader-track { background: #0C1A2E; }
    }
    #top-loader.top-loader-hidden {
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
    }
    .top-logo-wrap {
      position: relative;
      width: 152px;
      height: 196px;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .top-logo-ring {
      position: absolute;
      width: 112px;
      height: 112px;
      top: 4px;
      border-radius: 999px;
      border: 2px solid #D4930A;
      animation: topRingPulse 1.8s ease-out infinite;
    }
    .top-loader-logo {
      max-width: 144px;
      max-height: 188px;
      object-fit: contain;
      animation: topPulse 1.8s ease-in-out infinite;
      filter: drop-shadow(0 8px 20px rgba(30, 58, 95, 0.16));
    }
    .top-loader-panel {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
      max-height: 80px;
      overflow: hidden;
      transition: opacity 0.3s ease, max-height 0.4s ease, transform 0.35s ease;
    }
    #top-loader.top-loader-ready .top-loader-panel {
      opacity: 0;
      max-height: 0;
      transform: translateY(6px) scale(0.95);
      pointer-events: none;
    }
    #top-loader.top-loader-ready .top-logo-wrap {
      transform: scale(1.28);
    }
    #top-loader.top-loader-ready .top-loader-logo {
      animation-duration: 0.68s;
    }
    #top-loader.top-loader-ready .top-logo-ring {
      animation-duration: 0.68s;
      border-width: 2.5px;
    }
    @keyframes topPulse {
      0%, 100% { transform: scale(0.96); }
      50% { transform: scale(1.07); }
    }
    @keyframes topRingPulse {
      0% { transform: scale(0.94); opacity: 0.65; }
      75%, 100% { transform: scale(1.34); opacity: 0; }
    }
    .top-loader-track {
      width: min(320px, 82vw);
      height: 8px;
      background: #CBD5E1;
      border-radius: 999px;
      overflow: hidden;
    }
    .top-loader-fill {
      width: 0%;
      height: 100%;
      background: linear-gradient(90deg, #0C1C3C, #0C8C74, #EC9414);
      border-radius: 999px;
    }
  </style>"""

    body_html = f"""  <div id="top-loader" role="status" aria-live="polite" aria-label="Loading">
    <div class="top-logo-wrap">
      <div class="top-logo-ring"></div>
      <picture>
        <source srcset="logo/top_wordmark_dark.png" media="(prefers-color-scheme: dark)" />
        <img class="top-loader-logo" src="logo/top_wordmark_light.png" alt="TOP" />
      </picture>
    </div>
    <div id="top-loader-panel" class="top-loader-panel">
      <div class="top-loader-track">
        <div id="top-loader-fill" class="top-loader-fill"></div>
      </div>
    </div>
  </div>
  <script id="top-pwa-loader-script">
    (function () {{
      var expectedTotal = {expected_bytes};
      var ckDelta = {ck_delta};
      var ckAdjusted = false;
      var files = Object.create(null);
      var appZipDone = false;
      var downloadDone = false;
      var readyScheduled = false;
      var readyEnteredAt = 0;
      var appMounted = false;
      var hiddenDone = false;
      var shownBytes = 0;
      var lockedTotal = 0;
      var rafId = 0;
      var loaderEl = document.getElementById("top-loader");
      var fillEl = document.getElementById("top-loader-fill");

      function toAbsUrl(u) {{
        try {{
          return new URL(u, window.location.href).href;
        }} catch (_err) {{
          return String(u || "");
        }}
      }}

      function sumTrackedBytes() {{
        var total = 0;
        for (var k in files) {{
          if (Object.prototype.hasOwnProperty.call(files, k)) {{
            total += files[k].bytes;
          }}
        }}
        return total;
      }}

      function drawFrame() {{
        rafId = 0;
        if (!loaderEl) return;
        if (readyEnteredAt) return;
        var actual = sumTrackedBytes();
        var target = downloadDone ? lockedTotal : actual;
        var denom = downloadDone ? Math.max(lockedTotal, 1) : Math.max(expectedTotal, target, 1);

        var diff = target - shownBytes;
        if (Math.abs(diff) <= 8192 || hiddenDone) {{
          shownBytes = target;
        }} else {{
          shownBytes += diff * 0.24;
          rafId = requestAnimationFrame(drawFrame);
        }}

        var pct = Math.min(100, Math.max(0, (shownBytes / denom) * 100));
        if (fillEl) fillEl.style.width = pct.toFixed(1) + "%";

        if (downloadDone && !readyScheduled && shownBytes >= target) {{
          readyScheduled = true;
          setTimeout(enterReadyPhase, 160);
        }}
      }}

      function scheduleRender() {{
        if (!rafId && !readyEnteredAt) {{
          rafId = requestAnimationFrame(drawFrame);
        }}
      }}

      function enterReadyPhase() {{
        if (readyEnteredAt || !loaderEl) return;
        readyEnteredAt = Date.now();
        loaderEl.classList.add("top-loader-ready");
        if (appMounted) {{
          scheduleHideAfterDwell();
        }}
      }}

      function completeDownloadPhase() {{
        if (downloadDone) return;
        downloadDone = true;
        var actual = sumTrackedBytes();
        lockedTotal = actual > 0 ? actual : expectedTotal;
        scheduleRender();
        setTimeout(function () {{
          if (!readyEnteredAt && !readyScheduled) {{
            readyScheduled = true;
            enterReadyPhase();
          }}
        }}, 450);
      }}

      function finishHide() {{
        if (hiddenDone) return;
        hiddenDone = true;
        if (loaderEl) {{
          loaderEl.classList.add("top-loader-hidden");
          setTimeout(function () {{
            if (loaderEl && loaderEl.parentNode) loaderEl.parentNode.removeChild(loaderEl);
          }}, 380);
        }}
      }}

      function scheduleHideAfterDwell() {{
        if (hiddenDone) return;
        var elapsed = readyEnteredAt ? Date.now() - readyEnteredAt : 0;
        var waitMs = Math.max(0, 650 - elapsed);
        setTimeout(finishHide, waitMs);
      }}

      function recordFile(url, bytes, done) {{
        if (!url) return;
        var abs = toAbsUrl(url);
        try {{
          if (new URL(abs).origin !== window.location.origin) return;
        }} catch (_err) {{
          return;
        }}
        var b = Number(bytes) || 0;
        var prev = files[abs];
        if (!prev) {{
          files[abs] = {{ bytes: b, done: !!done }};
        }} else {{
          if (b > prev.bytes) prev.bytes = b;
          if (done) prev.done = true;
        }}
        if (
          !ckAdjusted &&
          ckDelta > 0 &&
          abs.indexOf("/canvaskit/canvaskit.wasm") !== -1 &&
          abs.indexOf("/chromium/") === -1
        ) {{
          ckAdjusted = true;
          expectedTotal += ckDelta;
        }}
        if (done && !appZipDone && abs.indexOf("/assets/app/app.zip") !== -1) {{
          appZipDone = true;
          setTimeout(completeDownloadPhase, 120);
        }}
        scheduleRender();
      }}

      if (typeof PerformanceObserver !== "undefined") {{
        try {{
          var perfObs = new PerformanceObserver(function (list) {{
            var entries = list.getEntries();
            for (var i = 0; i < entries.length; i++) {{
              var e = entries[i];
              var sz = e.decodedBodySize || e.encodedBodySize || e.transferSize || 0;
              if (e.name && sz > 0) {{
                recordFile(e.name, sz, true);
              }}
            }}
          }});
          perfObs.observe({{ type: "resource", buffered: true }});
        }} catch (_err) {{}}
      }}

      if (typeof BroadcastChannel !== "undefined") {{
        try {{
          var bc = new BroadcastChannel("top-pwa-progress");
          bc.onmessage = function (ev) {{
            if (ev && ev.data && ev.data.url) {{
              recordFile(ev.data.url, ev.data.bytes, ev.data.done);
            }}
          }};
        }} catch (_err) {{}}
      }}

      var origFetch = window.fetch;
      if (typeof origFetch === "function") {{
        window.fetch = function (input, init) {{
          var reqUrl = typeof input === "string" ? input : (input && input.url) || "";
          return origFetch.call(window, input, init).then(function (res) {{
            if (!res || !res.ok || !res.body || res.type === "opaque" || !reqUrl) return res;
            try {{
              var clone = res.clone();
              var reader = clone.body.getReader();
              var loaded = 0;
              (function pump() {{
                reader.read().then(function (step) {{
                  if (step.done) {{
                    recordFile(reqUrl, loaded, true);
                    return;
                  }}
                  loaded += step.value.byteLength;
                  recordFile(reqUrl, loaded, false);
                  pump();
                }}).catch(function () {{}});
              }})();
            }} catch (_err) {{}}
            return res;
          }});
        }};
      }}

      function onAppMounted() {{
        if (appMounted) return;
        appMounted = true;
        if (!downloadDone) {{
          completeDownloadPhase();
        }} else if (readyEnteredAt) {{
          scheduleHideAfterDwell();
        }}
      }}

      function isAppTitleReady() {{
        return Boolean(document.title && document.title.indexOf("COMFAR III") !== -1);
      }}

      var ticker = setInterval(function () {{
        if (appMounted) {{
          clearInterval(ticker);
          return;
        }}
        if (isAppTitleReady()) {{
          clearInterval(ticker);
          onAppMounted();
        }}
      }}, 200);

      var titleEl = document.querySelector("title");
      if (titleEl && typeof MutationObserver !== "undefined") {{
        var titleObs = new MutationObserver(function () {{
          if (isAppTitleReady()) {{
            titleObs.disconnect();
            clearInterval(ticker);
            onAppMounted();
          }}
        }});
        titleObs.observe(titleEl, {{ childList: true, characterData: true, subtree: true }});
      }}

      setTimeout(function () {{
        clearInterval(ticker);
        onAppMounted();
      }}, 120000);
      scheduleRender();
    }})();
  </script>"""
    return head_css, body_html


def patch_index_html(
    index_html: str,
    *,
    expected_bytes: int = _DEFAULT_EXPECTED_BYTES,
    ck_delta: int = 0,
) -> str:
    """Patch generated `index.html` for subpath CanvasKit, PWA metadata, pulsing loader, and SW."""
    patched = index_html

    # Ensure relative CanvasKit and local Pyodide paths resolve cleanly under `<base href="/TOP/">`.
    patched = patched.replace('canvasKitBaseUrl: "/canvaskit/"', 'canvasKitBaseUrl: "canvaskit/"')
    patched = re.sub(
        r'pyodideUrl:\s*"https://cdn\.jsdelivr\.net/pyodide/[^"]*"',
        'pyodideUrl: "./pyodide/pyodide.mjs"',
        patched,
        count=1,
    )

    # Ensure description and page title reflect TOP branding.
    patched = re.sub(
        r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
        f'<meta name="description" content="{PWA_DESCRIPTION}">',
        patched,
        count=1,
    )
    if '<meta name="theme-color"' not in patched:
        patched = patched.replace(
            '<meta charset="UTF-8">',
            f'<meta charset="UTF-8">\n  <meta name="theme-color" content="{PWA_THEME_COLOR}">',
            1,
        )
    patched = re.sub(
        r"<title>[^<]*</title>",
        "<title>TOP — توجیه اقتصادی پروژه</title>",
        patched,
        count=1,
    )

    head_css, body_loader = _build_loader_snippets(expected_bytes, ck_delta=ck_delta)
    if 'id="top-loader-style"' not in patched and "</head>" in patched:
        patched = patched.replace("</head>", f"{head_css}\n</head>", 1)
    if 'id="top-loader"' not in patched:
        patched = re.sub(
            r"<body[^>]*>",
            lambda m: f"{m.group(0)}\n{body_loader}",
            patched,
            count=1,
        )

    if 'id="top-pwa-sw-register"' not in patched:
        patched = patched.replace("</body>", f"{_SW_REGISTRATION_SNIPPET}\n</body>", 1)

    return patched


def ensure_runtime_pyodide_wheels(web_dir: Path) -> None:
    """Copy missing `loadPackage` runtime wheels (e.g. `msgpack`) if cached or downloadable."""
    pyodide_dir = web_dir / "pyodide"
    lock_path = pyodide_dir / "pyodide-lock.json"
    if not lock_path.is_file():
        return
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    version = str(lock.get("info", {}).get("version", ""))
    packages = lock.get("packages", {})
    needed_names = {"micropip", "packaging", "msgpack"}
    for pkg in packages.values():
        if pkg.get("name") not in needed_names:
            continue
        file_name = pkg.get("file_name")
        if not isinstance(file_name, str) or not file_name.endswith(".whl"):
            continue
        dest = pyodide_dir / file_name
        if dest.is_file():
            continue
        # First check local site-packages or flet cache if already cached
        cached = Path.home() / ".flet" / "pyodide" / version / file_name
        if cached.is_file():
            shutil.copy2(cached, dest)
            continue
        if version:
            import urllib.request

            url = f"https://cdn.jsdelivr.net/pyodide/v{version}/full/{file_name}"
            with contextlib.suppress(Exception):
                # Fall back gracefully when offline; `app.zip`'s `__pypackages__` supplies msgpack.
                urllib.request.urlretrieve(url, dest)


def postprocess_web_build(
    web_dir: Path = DEFAULT_BUILD_DIR,
    manifest_src: Path | None = None,
    app_version: str | None = None,
) -> dict[str, object]:
    """Apply PWA manifest, `index.html` patches, offline SW, and compute size metrics."""
    version = app_version or read_app_version()
    ensure_runtime_pyodide_wheels(web_dir)
    manifest_path = manifest_src or (ASSETS_DIR / "manifest.json")
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    (web_dir / "manifest.json").write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    worker_path = web_dir / "python-worker.js"
    if worker_path.is_file():
        worker_path.write_text(
            patch_python_worker_js(worker_path.read_text(encoding="utf-8")),
            encoding="utf-8",
        )

    expected_bytes = _estimate_startup_bytes(web_dir)
    ck_delta = _estimate_canvaskit_delta(web_dir)
    index_path = web_dir / "index.html"
    if index_path.is_file():
        index_path.write_text(
            patch_index_html(
                index_path.read_text(encoding="utf-8"),
                expected_bytes=expected_bytes,
                ck_delta=ck_delta,
            ),
            encoding="utf-8",
        )

    sw_path = web_dir / "flutter_service_worker.js"
    sw_source = build_service_worker_source(web_dir, version)
    sw_path.write_text(sw_source, encoding="utf-8")

    return measure_bundle_sizes(web_dir)


def measure_bundle_sizes(web_dir: Path = DEFAULT_BUILD_DIR) -> dict[str, object]:
    """Compute byte and MiB sizes across key `build/web` buckets."""
    total_bytes = 0
    bucket_bytes: dict[str, int] = {
        "flutter_wasm": 0,
        "flutter_js": 0,
        "canvaskit": 0,
        "pyodide": 0,
        "app_assets": 0,
        "other": 0,
    }
    file_count = 0
    for path in web_dir.rglob("*"):
        if not path.is_file():
            continue
        file_count += 1
        size = path.stat().st_size
        total_bytes += size
        rel = path.relative_to(web_dir).as_posix()
        if rel.startswith("canvaskit/"):
            bucket_bytes["canvaskit"] += size
        elif rel.startswith("pyodide/"):
            bucket_bytes["pyodide"] += size
        elif rel.startswith(("assets/", "fonts/", "icons/", "logo/", "splash/")):
            bucket_bytes["app_assets"] += size
        elif rel.endswith(".wasm"):
            bucket_bytes["flutter_wasm"] += size
        elif rel.endswith((".js", ".mjs", ".map")):
            bucket_bytes["flutter_js"] += size
        else:
            bucket_bytes["other"] += size

    return {
        "file_count": file_count,
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / (1024 * 1024), 2),
        "buckets_mib": {k: round(v / (1024 * 1024), 2) for k, v in bucket_bytes.items()},
    }


def _stage_src_assets() -> bool:
    """Copy `assets/` to `src/assets/` when `src/assets/` does not already exist."""
    if STAGED_SRC_ASSETS.exists():
        return False
    shutil.copytree(ASSETS_DIR, STAGED_SRC_ASSETS)
    return True


def run_build(
    *,
    base_url: str = "/TOP/",
    clear_cache: bool = False,
    flet_bin: str = "flet",
) -> dict[str, object]:
    """Run `flet build web` with `--no-cdn` and post-process the PWA bundle."""
    version = read_app_version()
    cmd = [
        flet_bin,
        "build",
        "web",
        "--yes",
        "--no-cdn",
        "--base-url",
        base_url,
        "--route-url-strategy",
        "hash",
        "--pwa-theme-color",
        PWA_THEME_COLOR,
        "--pwa-background-color",
        PWA_BACKGROUND_COLOR,
        "--build-version",
        version,
    ]
    if clear_cache:
        cmd.append("--clear-cache")

    env = os.environ.copy()
    flutter_default = Path.home() / "flutter" / "3.44.8" / "bin"
    if flutter_default.is_dir():
        env["PATH"] = f"{flutter_default}:{env.get('PATH', '')}"

    site_packages_dir = ROOT / "build" / "flutter" / "build" / "site-packages"
    package_hash = ROOT / "build" / ".hash" / "package"
    if not site_packages_dir.exists() and package_hash.is_file():
        package_hash.unlink()

    staged = _stage_src_assets()
    try:
        subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    finally:
        if staged and STAGED_SRC_ASSETS.exists():
            shutil.rmtree(STAGED_SRC_ASSETS)

    metrics = postprocess_web_build(DEFAULT_BUILD_DIR, app_version=version)
    return metrics


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for building and post-processing TOP's web PWA."""
    parser = argparse.ArgumentParser(description="Build TOP static Pyodide PWA bundle.")
    parser.add_argument("--base-url", default="/TOP/", help="Public base URL (default: /TOP/)")
    parser.add_argument("--clear-cache", action="store_true", help="Clear Flet template cache")
    parser.add_argument("--flet-bin", default="flet", help="Path or command name for flet CLI")
    args = parser.parse_args(argv)

    metrics = run_build(
        base_url=args.base_url,
        clear_cache=args.clear_cache,
        flet_bin=args.flet_bin,
    )
    print(f"TOP Web PWA build summary: {json.dumps(metrics, indent=2)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
