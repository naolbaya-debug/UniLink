"""Profile routes.

GET /me    - return the authenticated user's own profile.
POST /profile - update the authenticated user's own profile fields.

Both routes require authentication and act on g.user_id only.
"""

from flask import Blueprint, g, jsonify, request

from app.auth.decorators import require_auth
from app.db.query import execute, fetch_all, transaction
from app.db.users import get_own_profile, update_own_profile

profile = Blueprint("profile", __name__)


@profile.get("/me")
@require_auth
def me():
    """Return the current user's profile."""
    profile_data = get_own_profile(g.user_id)
    if profile_data is None:
        return jsonify({"error": "user_not_found"}), 404
    return jsonify(profile_data), 200


@profile.post("/profile")
@require_auth
def update_profile():
    """Update the current user's profile fields.

    Expects a JSON body with optional fields: nickname, real_name, department,
    gender. At least one field must be present. Returns the updated profile.
    """
    body = request.get_json(silent=True) or {}

    # Pydantic validation
    from pydantic import BaseModel, Field, field_validator, ValidationError
    from typing import Optional, Literal

    class ProfileUpdate(BaseModel):
        nickname: Optional[str] = Field(None, min_length=2, max_length=30)
        real_name: Optional[str] = Field(None, min_length=1, max_length=100)
        department: Optional[str] = Field(None, min_length=1, max_length=100)
        gender: Optional[Literal["male", "female"]] = None

        @field_validator("nickname", "real_name", "department", mode="before")
        @classmethod
        def _strip(cls, v):
            if v is None:
                return v
            return v.strip()

    try:
        data = ProfileUpdate(**body)
    except ValidationError as exc:
        problems = []
        for err in exc.errors():
            field = ".".join(str(x) for x in err["loc"])
            problems.append(f"{field}: {err['msg']}")
        return jsonify({"error": "invalid_input", "problems": problems}), 400

    # At least one field must be present
    values = data.model_dump(exclude_unset=True)
    if not values:
        return jsonify({"error": "invalid_input", "problems": ["at least one field must be provided"]}), 400

    updated = update_own_profile(
        g.user_id,
        nickname=values.get("nickname"),
        real_name=values.get("real_name"),
        department=values.get("department"),
        gender=values.get("gender"),
    )
    if updated is None:
        return jsonify({"error": "user_not_found"}), 404

    current_profile = get_own_profile(g.user_id)
    return jsonify(
        {
            "nickname": updated["nickname"],
            "gender": updated["gender"],
            "real_name": updated["real_name"],
            "department": updated["department"],
            "profile_complete": current_profile["profile_complete"],
        }
    ), 200


@profile.post("/profile/keywords")
@require_auth
def save_own_keywords():
    """Replace the authenticated user's keyword selection (5 to 10 items)."""
    from pydantic import BaseModel, StrictInt, ValidationError

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "invalid_input"}), 400

    class KeywordSelection(BaseModel):
        keyword_ids: list[StrictInt]

    try:
        data = KeywordSelection(**body)
    except ValidationError:
        return jsonify({"error": "invalid_input"}), 400

    keyword_ids = data.keyword_ids
    if len(keyword_ids) < 5 or len(keyword_ids) > 10:
        return jsonify({"error": "keyword_count_out_of_range"}), 400
    if len(set(keyword_ids)) != len(keyword_ids):
        return jsonify({"error": "duplicate_keyword_ids"}), 400

    sorted_ids = sorted(keyword_ids)
    with transaction() as conn:
        existing_rows = fetch_all(
            "SELECT id FROM keywords WHERE id = ANY(%s)",
            (sorted_ids,),
            conn=conn,
        )
        existing_ids = {row["id"] for row in existing_rows}
        if existing_ids != set(sorted_ids):
            return jsonify({"error": "unknown_keyword_id"}), 400

        execute(
            "DELETE FROM user_keywords WHERE user_id = %s::uuid",
            (g.user_id,),
            conn=conn,
        )
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO user_keywords (user_id, keyword_id)
                SELECT %s::uuid, selected.keyword_id
                FROM unnest(%s::int[]) AS selected(keyword_id)
                """,
                (g.user_id, sorted_ids),
            )

    return jsonify({"keyword_ids": sorted_ids}), 200
