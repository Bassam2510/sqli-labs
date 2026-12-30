"""
Challenge 1: In-band Error-Based SQL Injection (Sakila `film` table).

Scenario: a "view film by ID" lookup. The vulnerable version concatenates
the ID directly into a numeric context (no quotes), which is the classic
setup for error-based extraction via functions like extractvalue()/updatexml().
MySQL's own error text is reflected back to the client -- that reflection is
the "in-band, error-based" part.

Security fix: in Secure mode, film_id must be a strict integer; non-numeric
input is rejected before reaching the parameterized query.
"""
import re
from flask import Blueprint, request
import mysql.connector
from db_connection import get_conn
from utils import (
    timed_execute, challenge_response, require_json_fields, QueryTimeout
)

bp = Blueprint("error_based", __name__, url_prefix="/api/challenge/error-based")


@bp.route("", methods=["POST"])
@require_json_fields("mode", "product_id")
def error_based():
    # Keep the wire field name `product_id` so the existing frontend API
    # contract (runErrorBased) continues to work; the value now targets
    # `film.film_id`.
    data = request.get_json()
    mode = data["mode"]
    film_id = str(data["product_id"])

    conn = get_conn()
    cursor = conn.cursor()
    try:
        if mode == "vulnerable":
            # Intentionally unsafe: raw string interpolation, no quotes (numeric context).
            query = f"SELECT film_id, title, rental_rate FROM film WHERE film_id = {film_id}"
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
                # The whole point of error-based SQLi: the DB error is returned to the client.
                return challenge_response(query_shown, mode, success=False,
                                           error=str(db_err.msg))
        else:
            # Secure: validate as strict integer, then parameterize.
            if not re.fullmatch(r"\d+", film_id):
                return challenge_response(
                    query_shown="SELECT film_id, title, rental_rate FROM film WHERE film_id = %s"
                                "   -- rejected: not an integer",
                    mode=mode,
                    success=False,
                    validation_error=True,
                    message=(
                        "Input rejected in Secure mode: film_id must be a strict "
                        "integer. The parameterized query never saw this value."
                    ),
                )

            query = "SELECT film_id, title, rental_rate FROM film WHERE film_id = %s"
            query_shown = f"{query}   -- params: ({film_id!r},)"
            try:
                rows, columns, elapsed, truncated = timed_execute(
                    cursor, query, (film_id,)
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
