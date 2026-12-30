"""
Central place for getting a MySQL connection.
Reads connection info from environment variables so the same code works
locally (docker-compose) and if you later redeploy elsewhere (e.g. Railway).

Two pools:
  - get_conn()       : read-only app user (sqlilabs_app) for challenge queries
  - get_admin_conn() : admin user (sqlilabs_admin) for /api/reset-db only
"""
import os
import mysql.connector
from mysql.connector import pooling

_pool = None
_admin_pool = None


def _base_kwargs():
    return dict(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "sqlilabs"),
        autocommit=True,
        connection_timeout=10,
        read_timeout=8,    # > QUERY_TIMEOUT_MS (5s) so server-side cap fires first
        write_timeout=8,
    )


def get_pool():
    global _pool
    if _pool is None:
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        if not user or not password:
            raise RuntimeError(
                "DB_USER and DB_PASSWORD must be set (app read-only user). "
                "See .env.example."
            )
        _pool = pooling.MySQLConnectionPool(
            pool_name="sqlilabs_pool",
            pool_size=5,
            user=user,
            password=password,
            **_base_kwargs(),
        )
    return _pool


def get_admin_pool():
    global _admin_pool
    if _admin_pool is None:
        user = os.getenv("DB_ADMIN_USER")
        password = os.getenv("DB_ADMIN_PASSWORD")
        if not user or not password:
            raise RuntimeError(
                "DB_ADMIN_USER and DB_ADMIN_PASSWORD must be set (admin user for "
                "/api/reset-db). See .env.example."
            )
        _admin_pool = pooling.MySQLConnectionPool(
            pool_name="sqlilabs_admin_pool",
            pool_size=2,
            user=user,
            password=password,
            **_base_kwargs(),
        )
    return _admin_pool


def get_conn():
    return get_pool().get_connection()


def get_admin_conn():
    return get_admin_pool().get_connection()
