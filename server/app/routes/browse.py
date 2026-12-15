"""Browse routes.

GET /browse - return up to 20 people the authenticated caller can like.

The caller's gender is taken from g.user (loaded from the database by
require_auth), NEVER from the request. A report hides a user from the
reporter only; blocks apply in both directions.
"""

from flask import Blueprint, jsonify, g

from app.auth.decorators import require_auth
from app.db.query import fetch_all
from app.db.users import profile_complete_sql

browse = Blueprint("browse", __name__)

# Opposite-gender lookup. Keys/values are the only valid gender strings.
OPPOSITE_GENDER = {"male": "female", "female": "male"}

_BROWSE_SQL = f"""
    SELECT u.id, u.nickname, u.created_at,
           overlap.shared_count, overlap.shared_keywords
    FROM users u
    LEFT JOIN LATERAL (
        SELECT count(*)::int AS shared_count,
               COALESCE(
                   array_agg(k.name ORDER BY k.name),
                   ARRAY[]::text[]
               ) AS shared_keywords
        FROM user_keywords candidate_keywords
        JOIN user_keywords caller_keywords
          ON caller_keywords.keyword_id = candidate_keywords.keyword_id
         AND caller_keywords.user_id = %(me)s::uuid
        JOIN keywords k ON k.id = candidate_keywords.keyword_id
        WHERE candidate_keywords.user_id = u.id
    ) overlap ON TRUE
    WHERE u.status = 'active'
      AND u.id <> %(me)s::uuid
      AND u.gender = %(opposite)s
      AND {profile_complete_sql("u")}
      AND NOT EXISTS (
          SELECT 1 FROM likes l
          WHERE l.from_user_id = %(me)s::uuid AND l.to_user_id = u.id
      )
      AND NOT EXISTS (
          SELECT 1 FROM blocks b
          WHERE (b.blocker_id = %(me)s::uuid AND b.blocked_id = u.id)
             OR (b.blocked_id = %(me)s::uuid AND b.blocker_id = u.id)
      )
      AND NOT EXISTS (
          SELECT 1 FROM reports r
          WHERE r.reporter_id = %(me)s::uuid AND r.reported_id = u.id
      )
      AND NOT EXISTS (
          SELECT 1 FROM matches m
          WHERE least(m.user_a_id, m.user_b_id) = least(%(me)s::uuid, u.id)
            AND greatest(m.user_a_id, m.user_b_id) = greatest(%(me)s::uuid, u.id)
            AND m.unmatched_at IS NULL
      )
    ORDER BY overlap.shared_count DESC, u.created_at DESC, u.id ASC
    LIMIT 20
"""


@browse.get("/browse")
@require_auth
def browse_profiles():
    """Return up to 20 profiles the caller can like.

    Only id, nickname, created_at, shared_count and shared keyword names are
    returned. Real name, department, photo data, telegram fields, gender and
    non-shared keyword names are never exposed here.
    """
    if not g.user.get("profile_complete"):
        return jsonify({"error": "complete_profile_first"}), 400

    caller_gender = g.user.get("gender")
    opposite = OPPOSITE_GENDER.get(caller_gender)
    if opposite is None:
        # Defensive: g.user['gender'] should always be male/female when set.
        return jsonify({"error": "complete_profile_first"}), 400

    rows = fetch_all(
        _BROWSE_SQL,
        {"me": g.user_id, "opposite": opposite},
    )

    return jsonify(
        [
            {
                "id": str(row["id"]),
                "nickname": row["nickname"],
                "created_at": (
                    row["created_at"].isoformat() if row["created_at"] else None
                ),
                "shared_count": row["shared_count"],
                "shared_keywords": row["shared_keywords"],
            }
            for row in rows
        ]
    ), 200
