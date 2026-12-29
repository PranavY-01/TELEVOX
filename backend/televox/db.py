import os
from pathlib import Path

from sqlalchemy import URL, create_engine


def engine(role: str = "analyst_app"):
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username=role,
            password=Path("runtime", role).read_text(),
            host="127.0.0.1",
            port=int(os.getenv("DB_PORT", "5433")),
            database="televox",
        ),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 4, "options": "-c statement_timeout=5000"},
    )
