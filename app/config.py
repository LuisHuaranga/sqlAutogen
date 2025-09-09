from __future__ import annotations
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
QUERIES_DIR = ROOT / "queries"
DATOS_DIR = ROOT / "datos"
DATOS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(os.getenv("APP_DB", DATOS_DIR / "app.db")).resolve()
