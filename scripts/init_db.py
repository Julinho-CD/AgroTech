from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect


def main() -> None:
    schema = SITE / "agrotech" / "db" / "schema.sql"
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(schema.read_text(encoding="utf-8"))
        conn.commit()
    print("Banco AgroTech inicializado com schema PostgreSQL + pgvector.")


if __name__ == "__main__":
    main()
