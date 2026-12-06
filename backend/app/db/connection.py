from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg_pool import ConnectionPool

from backend.app.config import Settings


def _configure(conn: Connection) -> None:
    with conn.transaction():
        register_vector(conn)


def create_pool(settings: Settings | None = None) -> ConnectionPool:
    """Return an unopened pool; call init_db before opening it."""
    settings = settings or Settings()
    return ConnectionPool(settings.database_url, configure=_configure, open=False)
