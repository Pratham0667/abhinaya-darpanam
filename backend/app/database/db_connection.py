
import atexit
import os
from pathlib import Path
from threading import Lock

import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from dotenv import load_dotenv


# Locate the backend directory and load its .env file
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)

_POOL_MIN_CONNECTIONS = 1
_POOL_MAX_CONNECTIONS = 10
_pool_lock = Lock()
_connection_pool = None


class _PooledConnectionLease:
    """Expose a pooled psycopg2 connection with release-on-close semantics."""

    def __init__(self, pool, connection):
        self._pool = pool
        self._connection = connection
        self._released = False

    def __getattr__(self, name):
        return getattr(self._connection, name)

    @property
    def connection(self):
        return self._connection

    def close(self):
        if self._released:
            return

        self._released = True
        self._pool.putconn(
            self._connection,
            close=bool(self._connection.closed),
        )


def _get_connection_pool():
    global _connection_pool

    if _connection_pool is not None:
        return _connection_pool

    with _pool_lock:
        if _connection_pool is None:
            database_url = os.getenv("DATABASE_URL")

            if not database_url:
                raise RuntimeError(
                    "DATABASE_URL is missing. Check the backend .env file."
                )

            _connection_pool = ThreadedConnectionPool(
                minconn=_POOL_MIN_CONNECTIONS,
                maxconn=_POOL_MAX_CONNECTIONS,
                dsn=database_url,
                connect_timeout=10,
            )

    return _connection_pool

def get_connection():
    """
    Lease a PostgreSQL connection from the process-wide thread-safe pool.

    Returns:
        A connection-compatible lease. Calling close() returns it to the pool.

    Raises:
        RuntimeError: If DATABASE_URL is not configured.
        psycopg2.Error: If the database connection fails.
    """

    pool = _get_connection_pool()
    connection = pool.getconn()

    return _PooledConnectionLease(pool, connection)


def close_connection_pool():
    """Close pooled database connections during process shutdown."""
    global _connection_pool

    with _pool_lock:
        if _connection_pool is not None:
            _connection_pool.closeall()
            _connection_pool = None


atexit.register(close_connection_pool)
