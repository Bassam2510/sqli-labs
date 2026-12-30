"""
Challenge 3: Blind Boolean-Based SQL Injection (Sakila `customer` table).

Scenario: a customer-record verification endpoint:
  SELECT customer_id FROM customer WHERE email='<email>' AND last_name='<last_name>'
The application reveals only a true/false "Customer record found" signal and
masks raw DB errors and row contents. Students infer database contents purely
from that boolean signal.
"""
from flask import Blueprint, request
import mysql.connector
from db_connection import get_conn
from utils import (
    timed_execute, challenge_response, require_json_fields, QueryTimeout
)

bp = Blueprint("blind_boolean", __name__, url_prefix="/api/challenge/blind-boolean")


@bp.route("", methods=["POST"])
@require_json_fields("mode", "email", "last_name")
def blind_boolean():
    data = request.get_json()
    mode = data["mode"]
    email = str(data["email"])
    last_name = str(data["last_name"])

    conn = get_conn()
    cursor = conn.cursor()
    try:
        if mode == "vulnerable":
            query = (
                f"SELECT customer_id FROM customer WHERE email='{email}' "
                f"AND last_name='{last_name}'"
            )
            query_shown = query
            try:
                rows, _columns, elapsed, _truncated = timed_execute(cursor, query)
                found = len(rows) > 0
                return challenge_response(
                    query_shown, mode, success=found, elapsed_ms=elapsed,
                    message="Customer record found" if found else "No matching customer"
                )
            except QueryTimeout:
                return challenge_response(
                    query_shown, mode, success=False, timed_out=True,
                    message="No matching customer"
                )
            except mysql.connector.Error:
                # Masked on purpose -- a truly blind challenge doesn't leak DB errors.
                return challenge_response(
                    query_shown, mode, success=False,
                    message="No matching customer"
                )
        else:
            query = "SELECT customer_id FROM customer WHERE email=%s AND last_name=%s"
            query_shown = f"{query}   -- params: ({email!r}, {last_name!r})"
            try:
                rows, _columns, elapsed, _truncated = timed_execute(
                    cursor, query, (email, last_name)
                )
                found = len(rows) > 0
                return challenge_response(
                    query_shown, mode, success=found, elapsed_ms=elapsed,
                    message="Customer record found" if found else "No matching customer"
                )
            except QueryTimeout:
                return challenge_response(
                    query_shown, mode, success=False, timed_out=True,
                    message="No matching customer"
                )
            except mysql.connector.Error:
                return challenge_response(
                    query_shown, mode, success=False,
                    message="No matching customer"
                )
    finally:
        cursor.close()
        conn.close()
