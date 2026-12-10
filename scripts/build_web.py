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

PWA_THEME_COLOR = "#1E3A5F"
PWA_BACKGROUND_COLOR = "#F4F6F9"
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
_PRECACHE_DIRS: tuple[str, ...] = ("fonts", "icons", "splash/img")

_SW_REGISTRATION_SNIPPET = """  <script id="top-pwa-sw-register">
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", function () {
        navigator.serviceWorker
          .register("flutter_service_worker.js")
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
    for rel in ("index.html", "manifest.json", "main.dart.js", "assets/app/app.zip"):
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


def patch_index_html(index_html: str) -> str:
    """Patch generated `index.html` for subpath CanvasKit, PWA metadata, and SW."""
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

    index_path = web_dir / "index.html"
    if index_path.is_file():
        index_path.write_text(
            patch_index_html(index_path.read_text(encoding="utf-8")),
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
        elif rel.startswith(("assets/", "fonts/", "icons/", "splash/")):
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
