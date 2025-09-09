from __future__ import annotations
import sqlite3
from .config import DB_PATH, SQL_DIR

def connect() -> sqlite3.Connection:
    cn = sqlite3.connect(DB_PATH)
    cn.execute("PRAGMA foreign_keys = ON;")
    cn.row_factory = sqlite3.Row
    return cn

def migrate() -> None:
    files = sorted(SQL_DIR.glob("*.sql"))
    with connect() as cn:
        cn.execute("""CREATE TABLE IF NOT EXISTS _migrations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        );""")
        done = {r[0] for r in cn.execute("SELECT filename FROM _migrations")}
        for f in files:
            if f.name in done:
                continue
            cn.executescript(f.read_text(encoding="utf-8"))
            cn.execute("INSERT INTO _migrations(filename) VALUES (?)", (f.name,))
