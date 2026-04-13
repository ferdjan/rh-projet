from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class AppConfig:
    database_url: str
    demo_user: str | None


def load_config() -> AppConfig:
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if env_path.is_file():
        load_dotenv(env_path)
    else:
        load_dotenv()
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL manquant. Copiez .env.example vers .env et configurez PostgreSQL."
        )
    demo = os.getenv("DEMO_USER", "").strip() or None
    return AppConfig(database_url=url, demo_user=demo)
