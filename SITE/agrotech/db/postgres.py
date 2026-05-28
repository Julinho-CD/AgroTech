from __future__ import annotations

from contextlib import contextmanager
import socket
from typing import Iterator
from urllib.parse import urlparse

from agrotech.config import settings


def _preflight_tcp_connection() -> None:
    parsed = urlparse(settings.database_url)
    if parsed.scheme not in {"postgresql", "postgres"} or not parsed.hostname:
        return

    port = parsed.port or 5432
    try:
        with socket.create_connection((parsed.hostname, port), timeout=0.4):
            return
    except OSError as exc:
        raise RuntimeError(
            f"PostgreSQL nao esta acessivel em {parsed.hostname}:{port}."
        ) from exc


@contextmanager
def connect() -> Iterator[object]:
    """Abre conexao PostgreSQL quando psycopg estiver instalado.

    O MVP web local funciona sem banco externo, mas esta funcao deixa a camada
    pronta para persistir documentos, chunks, embeddings e interacoes no
    PostgreSQL + pgvector conforme o roadmap.
    """
    try:
        import psycopg  # type: ignore
    except Exception as exc:
        raise RuntimeError("Instale psycopg para usar PostgreSQL: pip install psycopg[binary]") from exc

    _preflight_tcp_connection()
    connection = psycopg.connect(
        settings.database_url,
        connect_timeout=settings.database_connect_timeout,
    )
    try:
        yield connection
    finally:
        connection.close()
