"""SQLite connection and schema helpers."""
import sqlite3
from pathlib import Path
from .config import DATABASE_PATH
SCHEMA_PATH = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn=sqlite3.connect(DATABASE_PATH, timeout=60)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn
def initialize_database():
    with get_connection() as conn: conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
