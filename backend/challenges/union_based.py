"""
Challenge 2: UNION-Based SQL Injection (Sakila `film` table).

Scenario: a film search box. The vulnerable version concatenates the
search term into a LIKE clause. `film` and `admin_secrets` both support a
3-column projection (int, varchar, varchar/decimal), so a UNION SELECT
payload against `admin_secrets` returns in-band.
"""
from flask import Blueprint, request
import mysql.connector
from db_connection import get_conn
from utils import (
    timed_execute, challenge_response, require_json_fields, QueryTimeout
)

bp = Blueprint("union_based", __name__, url_prefix="/api/challenge/union-based")


@bp.route("", methods=["POST"])
@require_json_fields("mode", "search")
def union_based():
    data = request.get_json()
    mode = data["mode"]
    search = str(data["search"])

    conn = get_conn()
    cursor = conn.cursor()
    try:
        if mode == "vulnerable":
            query = f"SELECT film_id, title, rental_rate FROM film WHERE title LIKE '%{search}%'"
            query_shown = query
            try:
                rows, columns, elapsed, truncated = timed_execute(cursor, query)
                return challenge_response(query_shown, mode, success=True,
                                           columns=columns, rows=rows,
                                           elapsed_ms=elapsed, truncated=truncated)
            except QueryTimeout as qt:
                return challenge_response(query_shown, mode, success=False,
                                           timed_out=True,
                                           message=f"Query timed out after {qt.timeout_ms} ms.")
            except mysql.connector.Error as db_err:
                return challenge_response(query_shown, mode, success=False,
                                           error=str(db_err.msg))
        else:
            query = "SELECT film_id, title, rental_rate FROM film WHERE title LIKE %s"
            param = f"%{search}%"
            query_shown = f"{query}   -- params: ({param!r},)"
            try:
                rows, columns, elapsed, truncated = timed_execute(
                    cursor, query, (param,)
                )
                return challenge_response(query_shown, mode, success=True,
                                           columns=columns, rows=rows,
                                           elapsed_ms=elapsed, truncated=truncated)
            except QueryTimeout as qt:
                return challenge_response(query_shown, mode, success=False,
                                           timed_out=True,
                                           message=f"Query timed out after {qt.timeout_ms} ms.")
            except mysql.connector.Error as db_err:
                return challenge_response(query_shown, mode, success=False,
                                           error=str(db_err.msg))
    finally:
        cursor.close()
        conn.close()
