"""Apply schema.sql and seed demo users. Run: python -m sap_usermgmt.db.init_db"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sap_usermgmt.app.config import load_config
from sap_usermgmt.db.connection import connect
from sap_usermgmt.db.repository import seed_demo_users


def _sql_statements(sql: str) -> list[str]:
    """Split DDL file into statements (psycopg3: one statement per execute)."""
    cleaned_lines: list[str] = []
    for line in sql.splitlines():
        if line.strip().startswith("--"):
            continue
        cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)
    parts = re.split(r";\s*\n", text)
    out: list[str] = []
    for p in parts:
        stmt = p.strip()
        if stmt:
            out.append(stmt)
    return out


def main() -> None:
    try:
        cfg = load_config()
    except RuntimeError as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    schema_path = Path(__file__).resolve().parent / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")

    conn = connect(cfg.database_url)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            for stmt in _sql_statements(sql):
                cur.execute(stmt + ";")
        conn.autocommit = False
        with conn:
            seed_demo_users(conn)
    finally:
        conn.close()

    print("Base initialisée : schéma + utilisateurs admin / hr_editor / hr_viewer.")


if __name__ == "__main__":
    main()
