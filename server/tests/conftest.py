"""Pytest fixtures for the test database and Flask test client."""

import pathlib
import os
import subprocess
import sys
import time

import pytest
from psycopg.rows import dict_row

# Tests must be able to construct the app without real Cloudinary credentials.
# These dummy values are never used for API calls by the test suite.
os.environ.setdefault("CLOUDINARY_CLOUD_NAME", "test-cloud")
os.environ.setdefault("CLOUDINARY_API_KEY", "test-api-key")
os.environ.setdefault("CLOUDINARY_API_SECRET", "test-api-secret")

from app import create_app
from app.config import Config
from app.db.query import fetch_all
from app.db.pool import get_pool
from app.services.jwt_service import sign_token
from scripts.seed_keywords import seed_keywords

MIGRATIONS_DIR = str(
    pathlib.Path(__file__).resolve().parent.parent / "migrations"
)


def _db_url_for_yoyo(url):
    """Convert postgres:// scheme to postgresql+psycopg:// for yoyo."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    return url


def _apply_migrations(database_url):
    """Apply all yoyo migrations to the given database."""
    result = subprocess.run(
        [
            sys.executable, "-m", "yoyo", "apply", "--batch",
            "-d", _db_url_for_yoyo(database_url),
            MIGRATIONS_DIR,
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Migration failed:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        )


def _exec(sql, params=(), fetch=False):
    """Execute a statement with autocommit; optionally return first row as dict."""
    with get_pool().connection() as conn:
        conn.autocommit = True
        conn.row_factory = dict_row
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if fetch:
                return cur.fetchone()
            return None


@pytest.fixture(scope="session")
def app():
    """Create the Flask app and apply all migrations to the test database once."""
    test_config = {"DATABASE_URL": Config.TEST_DATABASE_URL}
    application = create_app(test_config=test_config)
    _apply_migrations(Config.TEST_DATABASE_URL)
    with get_pool().connection() as conn:
        with conn.transaction():
            seed_keywords(conn)

    # Temporary protected route for token validation tests.
    from app.auth.decorators import require_auth

    @application.get("/_token_check")
    @require_auth
    def _token_check():
        from flask import g, jsonify
        return jsonify({"ok": True, "user_id": g.user_id}), 200

    # Register decorator test endpoints before the app handles any request.
    from app.auth.decorators import require_admin

    @application.get("/_protected")
    @require_auth
    def _protected():
        from flask import g, jsonify
        return jsonify({"user_id": g.user_id, "status": g.user["status"]}), 200

    @application.get("/_admin_only")
    @require_auth
    @require_admin
    def _admin_only():
        from flask import jsonify
        return jsonify({"admin": True}), 200

    yield application


@pytest.fixture(autouse=True)
def clean_db(app):
    """Truncate users cascade before every test so tests are isolated."""
    _exec("TRUNCATE users CASCADE")


@pytest.fixture
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture
def db_exec(app):
    """Execute SQL with autocommit (no return value)."""

    def exec_sql(sql, params=()):
        with get_pool().connection() as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(sql, params)

    return exec_sql


@pytest.fixture
def make_user(app):
    """Factory that inserts a user and returns (user_row, jwt_token).

    Args:
        telegram_id: Distinct Telegram id (auto-assigned if None).
        gender: User gender (default 'male').
        nickname: User nickname (default 'x').
        status: Account status (default 'active').
        is_admin: Admin flag (default False).
        **fields: Additional column/value pairs to insert.

    Returns:
        (user_row, jwt_token) where user_row is a dict and jwt_token is a str.
    """

    counter = [0]

    def factory(telegram_id=None, gender="male", nickname="xx", status="active",
                is_admin=False, photo_public_id="fake-photo-id", keywords=5,
                **fields):
        counter[0] += 1
        if telegram_id is None:
            telegram_id = 1000000 + counter[0]
        username = fields.pop("telegram_username", f"user_{telegram_id}")

        profile_photo_public_id = fields.pop("profile_photo_public_id", photo_public_id)
        account_photo_public_id = fields.pop("account_photo_public_id", photo_public_id)
        columns = ["telegram_id", "telegram_username", "nickname",
                   "gender", "status", "is_admin", "photo_public_id",
                   "profile_photo_public_id", "account_photo_public_id"]
        values = [
            telegram_id, username, nickname, gender, status, is_admin,
            photo_public_id, profile_photo_public_id, account_photo_public_id,
        ]
        for col, val in fields.items():
            columns.append(col)
            values.append(val)
        cols_sql = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(values))

        row = _exec(
            f"INSERT INTO users ({cols_sql}) VALUES ({placeholders}) "
            "RETURNING id, telegram_id, telegram_username, nickname, "
            "gender, status, is_admin, photo_public_id, profile_photo_public_id, "
            "account_photo_public_id, created_at",
            tuple(values),
            fetch=True,
        )
        if keywords:
            keyword_rows = fetch_all(
                "SELECT id FROM keywords ORDER BY id LIMIT %s", (keywords,)
            )
            if len(keyword_rows) != keywords:
                raise ValueError(f"Requested {keywords} keywords, but they are not seeded")
            keyword_ids = [keyword["id"] for keyword in keyword_rows]
            _exec(
                """
                INSERT INTO user_keywords (user_id, keyword_id)
                SELECT %s::uuid, unnest(%s::int[])
                """,
                (row["id"], keyword_ids),
            )
        token = sign_token(row["id"])
        return row, token

    return factory
