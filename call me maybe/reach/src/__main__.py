"""Entry point for `uv run python -m src` / `python -m src`.

Canonical logic lives in `main.py` (project root); this shim forwards to it
so both entry points (`python main.py` and `python -m src`) behave identically.
"""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from main import main as _main

    _main()
except ImportError:
    # Fallback: execute main.py by path (works even if root is not importable)
    runpy.run_path(str(ROOT / "main.py"), run_name="__main__")
