"""Shared helpers for challenge blueprints."""
import os
import time
from decimal import Decimal
from functools import wraps
from flask import jsonify
import mysql.connector


# ---------------------------------------------------------------------------
# Tunables (env-overridable)
# ---------------------------------------------------------------------------
QUERY_TIMEOUT_MS = int(os.getenv("QUERY_TIMEOUT_MS", "5000"))
MAX_ROWS = int(os.getenv("MAX_ROWS", "100"))


class QueryTimeout(Exception):
    """Raised when a challenge query exceeds QUERY_TIMEOUT_MS."""

    def __init__(self, timeout_ms):
        self.timeout_ms = timeout_ms
        super().__init__(f"Query exceeded {timeout_ms} ms")


def serialize_cell(val):
    if isinstance(val, (bytes, bytearray)):
        return val.decode("utf-8", errors="replace")
    if isinstance(val, Decimal):
        return float(val)
    return val


def serialize_rows(rows):
    if not rows:
        return []
    return [[serialize_cell(cell) for cell in row] for row in rows]


def _drain_result(cursor):
    """Discard unread rows in bounded batches."""
    while cursor.fetchmany(MAX_ROWS):
        pass


def timed_execute(cursor, query, params=None):
    """
    Run a query with a server-side execution cap.

    Returns (rows, column_names, elapsed_ms, truncated).
    Raises QueryTimeout on MySQL errno 3024 (MAX_EXECUTION_TIME exceeded).
    Raises mysql.connector.Error on any other DB error.
    """
    # Per-session execution cap (MySQL 8). MAX_EXECUTION_TIME applies to
    # SELECT statements, which is exactly what all four challenges run.
    try:
        cursor.execute(f"SET SESSION MAX_EXECUTION_TIME={QUERY_TIMEOUT_MS}")
    except mysql.connector.Error:
        # If the server doesn't support it for any reason, continue without;
        # the connector-level read_timeout remains a backstop.
        pass

    start = time.perf_counter()
    try:
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)

        # Fetch at most MAX_ROWS + 1 so we can detect truncation without
        # scanning an unbounded result set.
        raw_rows = cursor.fetchmany(MAX_ROWS + 1) if cursor.with_rows else []
        columns = [d[0] for d in cursor.description] if cursor.description else []
        truncated = len(raw_rows) > MAX_ROWS
        if truncated:
            raw_rows = raw_rows[:MAX_ROWS]
            _drain_result(cursor)
    except mysql.connector.Error as e:
        # errno 3024 == "Query execution was interrupted, maximum statement
        # execution time exceeded" (MySQL 8 MAX_EXECUTION_TIME).
        if getattr(e, "errno", None) == 3024:
            try:
                cursor.execute("KILL QUERY CONNECTION_ID()")
            except Exception:
                pass
            raise QueryTimeout(QUERY_TIMEOUT_MS) from e
        raise

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

    rows = serialize_rows(raw_rows)
    return rows, columns, elapsed_ms, truncated


def challenge_response(query_shown, mode, success=None, columns=None, rows=None,
                       elapsed_ms=None, error=None, message=None, extra=None,
                       truncated=False, total_rows=None, timed_out=False,
                       validation_error=False):
    """Uniform JSON envelope the Live Query Visualizer expects."""
    payload = {
        "mode": mode,
        "query": query_shown,
        "success": success,
        "columns": columns or [],
        "rows": rows or [],
        "row_count": len(rows) if rows is not None else 0,
        "elapsed_ms": elapsed_ms,
        "error": error,
        "message": message,
        "truncated": truncated,
        "total_rows": total_rows,
        "timed_out": timed_out,
        "validation_error": validation_error,
    }
    if extra:
        payload["extra"] = extra
    return jsonify(payload)


def require_json_fields(*fields):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            from flask import request
            data = request.get_json(silent=True) or {}
            missing = [f for f in fields if f not in data]
            if missing:
                return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400
            return fn(*args, **kwargs)
        return wrapper
    return decorator
