import datetime
import os
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional

import oracledb
from django.conf import settings

_pool: Optional[oracledb.ConnectionPool] = None
_client_initialized = False


def init_oracle_client() -> None:
    """Initialize Oracle Thick mode when ORACLE_CLIENT_LIB_DIR is configured (required for Oracle 11g)."""
    global _client_initialized
    if _client_initialized:
        return
    _client_initialized = True

    lib_dir = getattr(settings, "ORACLE_CLIENT_LIB_DIR", "") or os.getenv(
        "ORACLE_CLIENT_LIB_DIR", ""
    )
    if lib_dir and os.path.isdir(lib_dir):
        try:
            oracledb.init_oracle_client(lib_dir=lib_dir)
        except oracledb.Error as exc:
            if "already been initialized" not in str(exc):
                raise


def get_pool() -> oracledb.ConnectionPool:
    global _pool
    if _pool is not None:
        return _pool
    init_oracle_client()
    _pool = oracledb.create_pool(
        user=settings.ORACLE_USER,
        password=settings.ORACLE_PASSWORD,
        dsn=settings.ORACLE_CONNECT_STRING,
        min=1,
        max=10,
        increment=1,
        wait_timeout=5000,
        timeout=300,
        ping_interval=60,
    )
    return _pool


def _normalize_value(val: Any) -> Any:
    if isinstance(val, oracledb.LOB):
        return val.read()
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.isoformat()
    return val


def _rows_to_dicts(cursor: oracledb.Cursor) -> List[Dict[str, Any]]:
    if not cursor.description:
        return []
    cols = [col[0].lower() for col in cursor.description]
    rows: List[Dict[str, Any]] = []
    for raw in cursor.fetchall():
        rows.append({cols[i]: _normalize_value(raw[i]) for i in range(len(cols))})
    return rows


def query(sql: str, binds: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    pool = get_pool()
    with pool.acquire() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, binds or {})
            return _rows_to_dicts(cur)


def query_one(sql: str, binds: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    rows = query(sql, binds)
    return rows[0] if rows else None


def execute(
    sql: str, binds: Optional[Dict[str, Any]] = None, auto_commit: bool = True
) -> int:
    pool = get_pool()
    with pool.acquire() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, binds or {})
            if auto_commit:
                conn.commit()
            return cur.rowcount


def execute_returning_id(
    sql: str, binds: Dict[str, Any], out_var_name: str = "out_id"
) -> int:
    """Execute an INSERT ... RETURNING COL INTO :out_id statement atomically."""
    pool = get_pool()
    with pool.acquire() as conn:
        with conn.cursor() as cur:
            out_var = cur.var(oracledb.NUMBER)
            full_binds = {**binds, out_var_name: out_var}
            cur.execute(sql, full_binds)
            conn.commit()
            val = out_var.getvalue()
            if isinstance(val, list):
                return int(val[0])
            return int(val)


@contextmanager
def transaction() -> Generator[oracledb.Connection, None, None]:
    pool = get_pool()
    with pool.acquire() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def health_check() -> Dict[str, Any]:
    row = query_one("SELECT 1 AS OK, USER AS DB_USER FROM DUAL")
    return {"connected": True, "details": row}
