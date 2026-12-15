"""Authentication routes.

Handles Telegram WebApp login and local development sign-in, returning a
short-lived JWT for protected API requests.
"""

from flask import Blueprint, current_app, jsonify, request

from app.config import Config
from app.db.query import execute, fetch_one, transaction
from app.db.users import is_profile_complete
from app.services.jwt_service import sign_token
from app.services.telegram import verify_init_data

auth = Blueprint("auth", __name__)

DEV_ACCOUNTS = {
    "new_student": {
        "telegram_id": 910000000000001,
        "telegram_username": "unilink_dev_new",
        "nickname": None,
        "gender": None,
        "real_name": None,
        "department": None,
    },
    "student_male": {
        "telegram_id": 910000000000002,
        "telegram_username": "unilink_dev_male",
        "nickname": "Dev Alex",
        "gender": "male",
        "real_name": "Alex Dev",
        "department": "Computer Science",
    },
    "student_female": {
        "telegram_id": 910000000000003,
        "telegram_username": "unilink_dev_female",
        "nickname": "Dev Sam",
        "gender": "female",
        "real_name": "Sam Dev",
        "department": "Engineering",
    },
    "student_male_2": {
        "telegram_id": 910000000000004,
        "telegram_username": "unilink_dev_jordan",
        "nickname": "Jordan",
        "gender": "male",
        "real_name": "Jordan Bekele",
        "department": "Engineering",
    },
    "student_male_3": {
        "telegram_id": 910000000000005,
        "telegram_username": "unilink_dev_noah",
        "nickname": "Noah",
        "gender": "male",
        "real_name": "Noah Tesfaye",
        "department": "Medicine",
    },
    "student_male_4": {
        "telegram_id": 910000000000006,
        "telegram_username": "unilink_dev_eli",
        "nickname": "Eli",
        "gender": "male",
        "real_name": "Eli Solomon",
        "department": "Business",
    },
    "student_male_5": {
        "telegram_id": 910000000000007,
        "telegram_username": "unilink_dev_mika",
        "nickname": "Mika",
        "gender": "male",
        "real_name": "Mika Girma",
        "department": "Law",
    },
    "student_female_2": {
        "telegram_id": 910000000000008,
        "telegram_username": "unilink_dev_maya",
        "nickname": "Maya",
        "gender": "female",
        "real_name": "Maya Desta",
        "department": "Computer Science",
    },
    "student_female_3": {
        "telegram_id": 910000000000009,
        "telegram_username": "unilink_dev_nia",
        "nickname": "Nia",
        "gender": "female",
        "real_name": "Nia Alemu",
        "department": "Medicine",
    },
    "student_female_4": {
        "telegram_id": 910000000000010,
        "telegram_username": "unilink_dev_zoe",
        "nickname": "Zoe",
        "gender": "female",
        "real_name": "Zoe Kebede",
        "department": "Business",
    },
    "student_female_5": {
        "telegram_id": 910000000000011,
        "telegram_username": "unilink_dev_hana",
        "nickname": "Hana",
        "gender": "female",
        "real_name": "Hana Tadesse",
        "department": "Education",
    },
    "admin": {
        "telegram_id": 910000000000012,
        "telegram_username": "unilink_dev_admin",
        "nickname": "Campus Admin",
        "gender": "male",
        "real_name": "UniLink Development Admin",
        "department": "Student Affairs",
        "is_admin": True,
    },
}


@auth.post("/auth/telegram")
def telegram_login():
    """Verify Telegram initData and return a session JWT.

    Expects JSON body: {"init_data": "<raw initData query string>"}.
    Identity values (telegram_id, telegram_username) come only from the
    verified Telegram payload — never from the request body.
    """
    body = request.get_json(silent=True) or {}
    init_data_raw = body.get("init_data")
    if not isinstance(init_data_raw, str):
        return jsonify({"error": "invalid_init_data"}), 401

    verified = verify_init_data(init_data_raw, Config.TELEGRAM_BOT_TOKEN)
    if verified is None:
        return jsonify({"error": "invalid_init_data"}), 401

    telegram_id = verified["telegram_id"]
    telegram_username = verified["telegram_username"]

    row = fetch_one(
        """
        WITH upserted AS (
            INSERT INTO users (telegram_id, telegram_username)
            VALUES (%s, %s)
            ON CONFLICT (telegram_id)
            DO UPDATE SET telegram_username = excluded.telegram_username
            RETURNING id, nickname, gender, real_name, department,
                      profile_photo_public_id, account_photo_public_id, status
        )
        SELECT upserted.*,
               (SELECT count(*)::int FROM user_keywords
                WHERE user_id = upserted.id) AS keyword_count
        FROM upserted
        """,
        (telegram_id, telegram_username),
    )

    if row is None:
        return jsonify({"error": "invalid_init_data"}), 401

    if row["status"] == "banned":
        return jsonify({"error": "account_disabled"}), 403

    profile_complete = is_profile_complete(row)

    return (
        jsonify(
            {
                "token": sign_token(row["id"]),
                "user": {
                    "id": str(row["id"]),
                    "nickname": row["nickname"],
                    "gender": row["gender"],
                    "profile_complete": profile_complete,
                },
            }
        ),
        200,
    )


@auth.post("/auth/dev")
def development_login():
    """Issue a local development session for a fixed test account.

    This route is available only when explicitly enabled and Flask is running
    in debug mode. It never accepts a caller-supplied user id or profile.
    """
    if not current_app.debug or not current_app.config.get("DEV_AUTH_ENABLED"):
        return jsonify({"error": "not_found"}), 404

    body = request.get_json(silent=True) or {}
    account_key = body.get("account")
    account = DEV_ACCOUNTS.get(account_key)
    if account is None:
        return jsonify({"error": "invalid_input"}), 400

    with transaction() as conn:
        for dev_account in DEV_ACCOUNTS.values():
            execute(
                """
                INSERT INTO users (
                    telegram_id, telegram_username, nickname, gender, real_name,
                    department, is_admin
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (telegram_id)
                DO UPDATE SET telegram_username = excluded.telegram_username,
                              is_admin = excluded.is_admin
                """,
                (
                    dev_account["telegram_id"], dev_account["telegram_username"],
                    dev_account["nickname"], dev_account["gender"],
                    dev_account["real_name"], dev_account["department"],
                    dev_account.get("is_admin", False),
                ),
                conn=conn,
            )

        row = fetch_one(
            """
            SELECT id, nickname, gender, real_name, department,
                   profile_photo_public_id, account_photo_public_id,
                   status,
                   (SELECT count(*)::int FROM user_keywords
                    WHERE user_id = users.id) AS keyword_count
            FROM users WHERE telegram_id = %s
            """,
            (account["telegram_id"],),
            conn=conn,
        )

    if row is None:
        return jsonify({"error": "invalid_input"}), 400
    if row["status"] == "banned":
        return jsonify({"error": "account_disabled"}), 403

    profile_complete = is_profile_complete(row)
    return jsonify({
        "token": sign_token(row["id"]),
        "user": {
            "id": str(row["id"]),
            "nickname": row["nickname"],
            "gender": row["gender"],
            "profile_complete": profile_complete,
        },
    }), 200
