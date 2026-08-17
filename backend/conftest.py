"""
conftest.py
-----------

Pytest root configuration for EDU VISION backend tests.

Ensures:
1. The ``backend/`` directory is on sys.path so that
   ``from app.xxx import ...`` resolves correctly regardless of
   which directory pytest is invoked from.
2. The backend ``.env`` file is loaded before any test module is
   imported, preventing ``pydantic_settings`` from failing with
   missing SECRET_KEY / DATABASE_URL errors during collection.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Add the backend/ directory to sys.path
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# ---------------------------------------------------------------------------
# 2. Load the .env file so pydantic Settings() can find its required fields.
#    We use os.environ.setdefault so any values already set in the
#    environment take precedence (CI, docker, etc.).
# ---------------------------------------------------------------------------
_env_file = BACKEND_DIR / ".env"
if _env_file.exists():
    try:
        from dotenv import dotenv_values

        for key, value in dotenv_values(_env_file).items():
            if value is not None:
                os.environ.setdefault(key, value)
    except ImportError:
        # python-dotenv not installed; fall back to manual parsing
        for line in _env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

