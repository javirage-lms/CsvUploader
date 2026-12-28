from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    database_url: str
    reports_dir: Path


def load_settings() -> Settings:
    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError("Falta DATABASE_URL en el entorno o en el archivo .env")

    reports_dir = Path(os.getenv("REPORTS_DIR", "reports"))
    reports_dir.mkdir(parents=True, exist_ok=True)
    return Settings(database_url=database_url, reports_dir=reports_dir)
