"""Application configuration."""
from pathlib import Path
import os
ROOT_DIR = Path(__file__).resolve().parents[2]
_default = ROOT_DIR / "data" / "nyc_mobility.db"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(_default)))
if not DATABASE_PATH.is_absolute(): DATABASE_PATH = (ROOT_DIR / DATABASE_PATH).resolve()
