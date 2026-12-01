import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, URL


if os.environ.get("DATABASE_URL"):
    database_url = os.environ["DATABASE_URL"]
else:
    missing = [
        name
        for name in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")
        if not os.environ.get(name)
    ]
    if missing:
        raise RuntimeError(
            f"Set DATABASE_URL or provide these PostgreSQL settings: {', '.join(missing)}."
        )
    database_url = URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ.get("POSTGRES_HOST", "database"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )

engine = create_engine(database_url, pool_pre_ping=True)


def get_connection() -> Iterator[Connection]:
    with engine.connect() as connection:
        yield connection
