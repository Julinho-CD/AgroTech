from __future__ import annotations

import pytest

from agrotech.db.postgres import connect


def db_connection_or_skip():
    try:
        manager = connect()
        conn = manager.__enter__()
    except Exception as exc:
        pytest.skip(f"PostgreSQL indisponivel para teste de integracao: {exc}")
    return manager, conn

