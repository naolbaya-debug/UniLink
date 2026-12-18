"""Pass routes."""

from uuid import UUID

from flask import Blueprint, g, request

from app.auth.decorators import require_auth
from app.config import Config
from app.db.query import execute, fetch_one
from app.db.users import get_public_profile

pass_ = Blueprint("pass", __name__)

OPPOSITE_GENDER = {"male": "female", "female": "male"}


@pass_.post("/pass")
@require_auth
def pass_user():
    """Record a pass from the authenticated user to another user.

    Body: {"to_user_id": "<uuid>"}

    Returns 204 on success.
    Returns 401 if no token / invalid token.
    Returns 400 for invalid UUID or self-pass.
    Returns 404 for nonexistent, banned, same-gender, or blocked targets.
    The same generic 404 body is returned on all target validation failures.

    The from_user_id in the body, if present, is ignored; from_user_id is always
    g.user_id (the authenticated user).
    """
    body = request.get_json(silent=True) or {}
    to_user_id_raw = body.get("to_user_id")

    # Validate to_user_id is a UUID.
    if to_user_id_raw is None:
        return jsonify({"error": "invalid_input"}), 400

    try:
        to_user_id = str(UUID(str(to_user_id_raw)))
    except (ValueError, TypeError):
        return jsonify({"error": "invalid_input"}), 400

    me = str(g.user_id)

    # Reject self-pass.
    if to_user_id == me:
        return jsonify({"error": "invalid_input"}), 400

    # --- Target validation (SAME as /like) ---

    # Target must exist and be active.
    target = fetch_one(
        "SELECT id, status, gender FROM users WHERE id = %s::uuid",
        (to_user_id,),
    )
    if target is None or target["status"] != "active":
        return jsonify({"error": "not_found"}), 404

    # Target must be opposite gender.
    caller_gender = g.user.get("gender")
    opposite = OPPOSITE_GENDER.get(caller_gender)
    if opposite is None or target["gender"] != opposite:
        return jsonify({"error": "not_found"}), 404

    # Neither user may block the other way.
    blocker = fetch_one(
        "SELECT 1 FROM blocks WHERE blocker_id = %s::uuid AND blocked_id = %s::uuid",
        (me, to_user_id),
    )
    blocked = fetch_one(
        "SELECT 1 FROM blocks WHERE blocker_id = %s::uuid AND blocked_id = %s::uuid",
        (to_user_id, me),
    )
    if blocker is not None or blocked is not None:
        return jsonify({"error": "not_found"}), 404

    # Insert the pass row with from_user_id = g.user_id.
    execute(
        "INSERT INTO passes (from_user_id, to_user_id) VALUES (%s::uuid, %s::uuid)",
        (me, to_user_id),
    )

    return "", 204
