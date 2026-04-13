from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

import psycopg
from psycopg import Connection


def connect(database_url: str) -> Connection:
    return psycopg.connect(database_url, autocommit=False)


@contextmanager
def connection_ctx(database_url: str) -> Generator[Connection, None, None]:
    conn = connect(database_url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
