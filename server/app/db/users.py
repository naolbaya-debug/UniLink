"""User profile data access.

This is the ONLY module allowed to read user rows for other people. No route
may run 'SELECT *' on users or read another user's row except through the
functions defined here.
"""

from datetime import datetime, timezone

from app.config import Config
from app.db.query import fetch_all, fetch_one, execute
from app.services.cloudinary_service import build_signed_photo_url


# Keep the profile-completion policy in one place. SQL callers use the
# alias-aware fragment; Python callers evaluate the same canonical fields.
PROFILE_COMPLETE_FIELDS = (
    "nickname",
    "gender",
    "real_name",
    "department",
    "profile_photo_public_id",
    "account_photo_public_id",
)
PROFILE_MIN_KEYWORDS = 5


def is_profile_complete(user):
    """Return whether canonical profile fields and keyword minimum are met."""
    return (
        all(user.get(field) is not None for field in PROFILE_COMPLETE_FIELDS)
        and user.get("keyword_count", 0) >= PROFILE_MIN_KEYWORDS
    )


def profile_complete_sql(alias=None):
    """Return the shared SQL predicate for a complete profile.

    ``alias`` is an internal SQL alias, restricted to known callers.
    """
    if alias not in (None, "u", "users"):
        raise ValueError("Unsupported profile completeness SQL alias")
    prefix = f"{alias}." if alias else ""
    conditions = [
        f"{prefix}{field} IS NOT NULL" for field in PROFILE_COMPLETE_FIELDS
    ]
    conditions.append(
        "(SELECT count(*) FROM user_keywords profile_keywords "
        f"WHERE profile_keywords.user_id = {prefix}id) >= {PROFILE_MIN_KEYWORDS}"
    )
    return " AND ".join(conditions)


def get_own_profile(user_id):
    """Return the authenticated user's own profile fields.

    Returns public own-profile fields, completeness, and a boolean photo flag.
    The private Cloudinary public ID is never returned.
    """
    row = fetch_one(
        """
        SELECT nickname, gender, real_name, department,
               profile_photo_public_id, account_photo_public_id,
               is_admin, likes_sent_today, likes_reset_at
        FROM users
        WHERE id = %s
        """,
        (user_id,),
    )
    if row is None:
        return None
    keyword_rows = fetch_all(
        """
        SELECT keyword_id
        FROM user_keywords
        WHERE user_id = %s::uuid
        ORDER BY keyword_id
        """,
        (user_id,),
    )
    keyword_count = len(keyword_rows)

    # Daily like remaining: if the reset timestamp is before today's UTC
    # midnight, the counter has rolled over and the user gets the full limit.
    today_midnight = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    if row["likes_reset_at"] < today_midnight:
        likes_remaining = Config.LIKES_PER_DAY
    else:
        likes_remaining = max(0, Config.LIKES_PER_DAY - row["likes_sent_today"])

    return {
        "nickname": row["nickname"],
        "gender": row["gender"],
        "real_name": row["real_name"],
        "department": row["department"],
        "profile_complete": is_profile_complete(
            {**row, "keyword_count": keyword_count}
        ),
        "has_photo": row["profile_photo_public_id"] is not None,
        "has_account_photo": row["account_photo_public_id"] is not None,
        "profile_photo_url": (
            build_signed_photo_url(row["profile_photo_public_id"])
            if row["profile_photo_public_id"] else None
        ),
        # Signed account-photo URL is returned only by the authenticated /me
        # endpoint so owners can preview their private match photo.
        "account_photo_url": (
            build_signed_photo_url(row["account_photo_public_id"])
            if row["account_photo_public_id"] else None
        ),
        "is_admin": bool(row["is_admin"]),
        "keyword_ids": [item["keyword_id"] for item in keyword_rows],
        "keyword_count": keyword_count,
        "likes_remaining_today": likes_remaining,
    }


def update_own_profile(user_id, nickname=None, real_name=None, department=None, gender=None):
    """Update only the columns explicitly passed on the authenticated user's row.

    Gender is special: it uses COALESCE so it can be set once (when NULL) and
    never changed afterward. Returns the updated row dict, or None if the user
    does not exist.
    """
    updates = []
    params = []

    if nickname is not None:
        updates.append("nickname = %s")
        params.append(nickname)
    if real_name is not None:
        updates.append("real_name = %s")
        params.append(real_name)
    if department is not None:
        updates.append("department = %s")
        params.append(department)
    if gender is not None:
        updates.append("gender = COALESCE(gender, %s)")
        params.append(gender)

    if not updates:
        return None

    params.append(user_id)
    sql = f"""
        UPDATE users
        SET {', '.join(updates)}
        WHERE id = %s
        RETURNING id, nickname, gender, real_name, department, status,
                  profile_photo_public_id, account_photo_public_id
    """
    return fetch_one(sql, tuple(params))


def set_own_photo(user_id, public_id, purpose="account"):
    """Set the caller's photo and return the previous private asset id.

    The old value is captured while the user's row is locked, in the same
    statement that updates it, so replacement cleanup targets the correct
    previous asset.
    """
    row = fetch_one(
        """
        WITH previous AS MATERIALIZED (
            SELECT profile_photo_public_id, account_photo_public_id
            FROM users
            WHERE id = %s::uuid
            FOR UPDATE
        ), updated AS (
            UPDATE users
            SET profile_photo_public_id = CASE WHEN %s = 'profile' THEN %s ELSE profile_photo_public_id END,
                account_photo_public_id = CASE WHEN %s = 'account' THEN %s ELSE account_photo_public_id END
            WHERE id = %s::uuid
              AND EXISTS (SELECT 1 FROM previous)
            RETURNING id
        )
        SELECT CASE
            WHEN previous.photo_public_id IS DISTINCT FROM previous.other_photo_id
            THEN previous.photo_public_id
            ELSE NULL
        END AS photo_public_id
        FROM (
            SELECT
                CASE WHEN %s = 'profile' THEN profile_photo_public_id
                     ELSE account_photo_public_id END AS photo_public_id,
                CASE WHEN %s = 'profile' THEN account_photo_public_id
                     ELSE profile_photo_public_id END AS other_photo_id
            FROM previous
        ) AS previous
        JOIN updated ON true
        """,
        (user_id, purpose, public_id, purpose, public_id, user_id, purpose, purpose),
    )
    return row["photo_public_id"] if row is not None else None


def get_public_profile(user_id):
    """Return only the public fields of a user: id, nickname, created_at."""
    row = fetch_one(
        """
        SELECT id, nickname, created_at
        FROM users
        WHERE id = %s
        """,
        (user_id,),
    )
    if row is None:
        return None
    return {
        "id": str(row["id"]),
        "nickname": row["nickname"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }


def get_revealed_profile(match, me):
    """Return the OTHER participant's revealable profile fields.

    Selects nickname, gender, real_name and department of the participant who
    is not ``me``. Refuses (returns None) if that other user is banned or does
    not exist, so the route can return a uniform 404.

    This is part of app/db/users.py -- the ONLY module allowed to read user
    rows for other people -- and is only reachable from a match-scoped route
    that has already verified the caller participates in ``match``.

    Args:
        match: A match row dict (from get_active_match_for_user).
        me: The authenticated caller's id (a string UUID).

    Returns:
        A dict with keys nickname, gender, real_name, department, or None if
        the other participant is banned or missing.
    """
    from app.db.query import fetch_one

    other_id = (
        match["user_b_id"]
        if str(match["user_a_id"]) == str(me)
        else match["user_a_id"]
    )

    row = fetch_one(
        """
        SELECT nickname, gender, real_name, department, account_photo_public_id
        FROM users
        WHERE id = %s::uuid
          AND status = 'active'
        """,
        (other_id,),
    )
    if row is None:
        return None
    return {
        "nickname": row["nickname"],
        "gender": row["gender"],
        "real_name": row["real_name"],
        "department": row["department"],
        "photo_url": (
            build_signed_photo_url(row["account_photo_public_id"])
            if row["account_photo_public_id"] else None
        ),
    }
