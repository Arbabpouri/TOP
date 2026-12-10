"""Smoke test: project skeleton is importable and `core` stays Flet-free."""

import subprocess
import sys

import core


def test_version() -> None:
    assert core.__version__ == "1.0.0"


def test_core_does_not_import_flet() -> None:
    # Fresh interpreter: other plugins in the pytest process may import flet.
    code = "import sys, core; sys.exit(1 if 'flet' in sys.modules else 0)"
    result = subprocess.run([sys.executable, "-c", code], check=False, env={"PYTHONPATH": "src"})
    assert result.returncode == 0
