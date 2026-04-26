import os
import json
import hashlib
from functools import wraps

import psycopg2
import psycopg2.extras
from flask import Flask, request, jsonify
from dotenv import load_dotenv


load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/lab8_audit"
)

APP_PORT = int(os.getenv("APP_PORT", "5000"))

app = Flask(__name__)


def get_connection():
    return psycopg2.connect(DATABASE_URL)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def write_audit_log(event_type, user_id=None, username=None, details=None):
    ip_address = request.remote_addr
    request_path = request.path

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit_log 
                    (event_type, user_id, username, ip_address, request_path, details)
                VALUES 
                    (%s, %s, %s, %s, %s, %s)
                """,
                (
                    event_type,
                    user_id,
                    username,
                    ip_address,
                    request_path,
                    json.dumps(details or {})
                )
            )


def get_current_user():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.replace("Bearer ", "").strip()

    username_by_token = {
        "teacher-token": "teacher",
        "student-token": "student"
    }

    username = username_by_token.get(token)

    if not username:
        return None

    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT id, username, role FROM users WHERE username = %s",
                (username,)
            )
            return cur.fetchone()


def require_role(required_role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user = get_current_user()

            if user is None:
                write_audit_log(
                    event_type="UNAUTHORIZED_ACCESS",
                    details={
                        "reason": "Missing or invalid token",
                        "required_role": required_role,
                        "method": request.method
                    }
                )

                return jsonify({
                    "error": "Unauthorized access attempt logged"
                }), 401

            if user["role"] != required_role:
                write_audit_log(
                    event_type="UNAUTHORIZED_ACCESS",
                    user_id=user["id"],
                    username=user["username"],
                    details={
                        "reason": "Insufficient permissions",
                        "required_role": required_role,
                        "actual_role": user["role"],
                        "method": request.method
                    }
                )

                return jsonify({
                    "error": "Forbidden access attempt logged"
                }), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator


@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "message": "Lab 8: Audit and event logging",
        "endpoints": {
            "login": "POST /login",
            "change_grade": "PUT /grades/<grade_id>",
            "admin_area": "GET /admin",
            "audit_log": "GET /audit-log"
        }
    })


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        write_audit_log(
            event_type="USER_LOGIN_FAILED",
            username=username,
            details={
                "reason": "Username or password is empty"
            }
        )

        return jsonify({
            "error": "Username and password are required"
        }), 400

    password_hash = hash_password(password)

    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, username, role
                FROM users
                WHERE username = %s AND password_hash = %s
                """,
                (username, password_hash)
            )

            user = cur.fetchone()

    if user is None:
        write_audit_log(
            event_type="USER_LOGIN_FAILED",
            username=username,
            details={
                "reason": "Invalid login or password"
            }
        )

        return jsonify({
            "error": "Invalid credentials"
        }), 401

    write_audit_log(
        event_type="USER_LOGIN_SUCCESS",
        user_id=user["id"],
        username=user["username"],
        details={
            "role": user["role"]
        }
    )

    token = "teacher-token" if user["role"] == "teacher" else "student-token"

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        },
        "token": token
    })


@app.route("/grades/<int:grade_id>", methods=["PUT"])
@require_role("teacher")
def change_grade(grade_id):
    user = get_current_user()
    data = request.get_json() or {}

    new_grade = data.get("grade")

    if new_grade is None:
        return jsonify({
            "error": "Field 'grade' is required"
        }), 400

    try:
        new_grade = int(new_grade)
    except ValueError:
        return jsonify({
            "error": "Grade must be an integer"
        }), 400

    if new_grade < 1 or new_grade > 100:
        return jsonify({
            "error": "Grade must be between 1 and 100"
        }), 400

    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, student_id, subject, grade
                FROM grades
                WHERE id = %s
                """,
                (grade_id,)
            )

            old_record = cur.fetchone()

            if old_record is None:
                return jsonify({
                    "error": "Grade record not found"
                }), 404

            old_grade = old_record["grade"]

            cur.execute(
                """
                UPDATE grades
                SET grade = %s,
                    updated_at = NOW()
                WHERE id = %s
                RETURNING id, student_id, subject, grade, updated_at
                """,
                (new_grade, grade_id)
            )

            updated_record = cur.fetchone()

    write_audit_log(
        event_type="GRADE_CHANGED",
        user_id=user["id"],
        username=user["username"],
        details={
            "grade_id": grade_id,
            "student_id": old_record["student_id"],
            "subject": old_record["subject"],
            "old_grade": old_grade,
            "new_grade": new_grade
        }
    )

    return jsonify({
        "message": "Grade changed successfully",
        "grade": updated_record
    })


@app.route("/admin", methods=["GET"])
@require_role("admin")
def admin_area():
    return jsonify({
        "message": "Admin area"
    })


@app.route("/audit-log", methods=["GET"])
@require_role("teacher")
def get_audit_log():
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, event_type, user_id, username, ip_address, request_path, details, created_at
                FROM audit_log
                ORDER BY created_at DESC
                LIMIT 100
                """
            )

            logs = cur.fetchall()

    return jsonify(logs)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=APP_PORT, debug=True)
