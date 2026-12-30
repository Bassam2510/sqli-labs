"""
Challenge 4: Blind Time-Based SQL Injection.

Scenario: a "check username availability" lookup against `users`. The response
body is identical regardless of input; the only signal is response latency.
"""
from flask import Blueprint, request
import mysql.connector
from db_connection import get_conn
from utils import (
    timed_execute, challenge_response, require_json_fields, QueryTimeout
)

bp = Blueprint("blind_time", __name__, url_prefix="/api/challenge/blind-time")


@bp.route("", methods=["POST"])
@require_json_fields("mode", "username")
def blind_time():
    data = request.get_json()
    mode = data["mode"]
    username = str(data["username"])

    conn = get_conn()
    cursor = conn.cursor()
    try:
        if mode == "vulnerable":
            query = f"SELECT id FROM users WHERE username='{username}'"
            query_shown = query
            try:
                _rows, _columns, elapsed, _truncated = timed_execute(cursor, query)
                return challenge_response(
                    query_shown, mode, success=None, elapsed_ms=elapsed,
                    message="Request processed"
                )
            except QueryTimeout as qt:
                return challenge_response(
                    query_shown, mode, success=None, timed_out=True,
                    message=f"Request timed out after {qt.timeout_ms} ms"
                )
            except mysql.connector.Error:
                return challenge_response(
                    query_shown, mode, success=None,
                    message="Request processed"
                )
        else:
            query = "SELECT id FROM users WHERE username=%s"
            query_shown = f"{query}   -- params: ({username!r},)"
            try:
                _rows, _columns, elapsed, _truncated = timed_execute(
                    cursor, query, (username,)
                )
                return challenge_response(
                    query_shown, mode, success=None, elapsed_ms=elapsed,
                    message="Request processed"
                )
            except QueryTimeout as qt:
                return challenge_response(
                    query_shown, mode, success=None, timed_out=True,
                    message=f"Request timed out after {qt.timeout_ms} ms"
                )
            except mysql.connector.Error:
                return challenge_response(
                    query_shown, mode, success=None,
                    message="Request processed"
                )
    finally:
        cursor.close()
        conn.close()
