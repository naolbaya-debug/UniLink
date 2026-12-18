"""Tests for the /pass endpoint.

Covers: valid pass inserting a row, self-pass 400, invalid UUID 400,
target validation (nonexistent / banned / same-gender / blocked all return
the identical 404 body), forged from_user_id ignored, no token 401,
and passing does not create a like or a match.
"""

from uuid import UUID

from app.db.query import fetch_all, fetch_one


def _post_pass(client, token, body=None):
    """POST /pass with optional body and Authorization token."""
    return client.post(
        "/pass",
        json=body if body is not None else {},
        headers={"Authorization": f"Bearer {token}"},
        content_type="application/json",
    )


def _like_row(me, target):
    return fetch_one(
        "SELECT id FROM likes WHERE from_user_id = %s AND to_user_id = %s",
        (me, target),
    )


def _pass_row(me, target):
    return fetch_one(
        "SELECT id FROM passes WHERE from_user_id = %s AND to_user_id = %s",
        (me, target),
    )


def test_valid_pass_inserts_one_row(client, make_user):
    """A valid pass inserts one row into the passes table."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=50001,
                          real_name="R", department="D")
    target, _ = make_user(gender="female", nickname="Target", telegram_id=50002,
                          real_name="R", department="D")

    response = _post_pass(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 204, response.get_data(as_text=True)

    # Exactly one pass row.
    row = _pass_row(me["id"], target["id"])
    assert row is not None
    # No duplicate.
    rows = fetch_all(
        "SELECT id FROM passes WHERE from_user_id = %s AND to_user_id = %s",
        (me["id"], target["id"]),
    )
    assert len(rows) == 1


def test_self_pass_returns_400(client, make_user):
    """A pass to oneself returns 400."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=51001,
                          real_name="R", department="D")

    response = _post_pass(client, token, {"to_user_id": str(me["id"])})
    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_input"}


def test_invalid_uuid_returns_400(client, make_user):
    """An invalid UUID in to_user_id returns 400."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=52001,
                          real_name="R", department="D")

    response = _post_pass(client, token, {"to_user_id": "not-a-uuid"})
    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_input"}


def test_nonexistent_target_returns_404(client, make_user):
    """A nonexistent target returns 404 with {\"error\": \"not_found\"}."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=53001,
                          real_name="R", department="D")

    response = _post_pass(client, token, {"to_user_id": "00000000-0000-0000-0000-000000000001"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}


def test_banned_target_returns_404(client, make_user, db_exec):
    """A banned target returns 404 with {\"error\": \"not_found\"}."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=54001,
                          real_name="R", department="D")
    banned, _ = make_user(gender="female", nickname="Banned", telegram_id=54002,
                          real_name="R", department="D", status="banned")

    db_exec(
        "INSERT INTO blocks (blocker_id, blocked_id) VALUES (%s, %s)",
        (me["id"], banned["id"]),
    )

    response = _post_pass(client, token, {"to_user_id": str(banned["id"])})
    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}


def test_same_gender_target_returns_404(client, make_user):
    """A same-gender target returns 404 with {\"error\": \"not_found\"}."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=55001,
                          real_name="R", department="D")
    same, _ = make_user(gender="male", nickname="Same", telegram_id=55002,
                        real_name="R", department="D")

    response = _post_pass(client, token, {"to_user_id": str(same["id"])})
    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}


def test_blocked_target_returns_404(client, make_user, db_exec):
    """A blocked target returns 404 with {\"error\": \"not_found\"}."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=56001,
                          real_name="R", department="D")
    target, _ = make_user(gender="female", nickname="Target", telegram_id=56002,
                          real_name="R", department="D")

    # me blocks target
    db_exec(
        "INSERT INTO blocks (blocker_id, blocked_id) VALUES (%s, %s)",
        (me["id"], target["id"]),
    )

    response = _post_pass(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}


def test_forged_from_user_id_is_ignored(client, make_user):
    """A forged from_user_id in the body is ignored; pass uses g.user_id."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=57001,
                          real_name="R", department="D")
    target, _ = make_user(gender="female", nickname="Target", telegram_id=57002,
                          real_name="R", department="D")
    impostor = "00000000-0000-0000-0000-000000000001"

    response = _post_pass(
        client, token,
        {"to_user_id": str(target["id"]), "from_user_id": impostor},
    )
    assert response.status_code == 204, response.get_data(as_text=True)

    # The pass is recorded from g.user_id, never from the forged from_user_id.
    row = _pass_row(me["id"], target["id"])
    assert row is not None
    # No pass from the impostor.
    impostor_row = _pass_row(impostor, target["id"])
    assert impostor_row is None


def test_no_token_returns_401(client, app):
    """No / invalid token returns 401."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=58001,
                          real_name="R", department="D")

    # Make a request without Authorization header.
    response = client.post(
        "/pass",
        json={"to_user_id": str(me["id"])},
        content_type="application/json",
    )
    assert response.status_code == 401
    assert response.get_json() == {"error": "unauthorized"}


def test_passing_does_not_create_like_or_match(client, make_user, db_exec):
    """Passing does not create a like or a match."""
    me, token = make_user(gender="male", nickname="Me", telegram_id=59001,
                          real_name="R", department="D")
    target, target_token = make_user(gender="female", nickname="Target",
                                      telegram_id=59002,
                                      real_name="R", department="D")

    # Like the target first (creates a like but no match since target hasn't liked back).
    from app.tests.test_like import _post_like, _like_row
    _post_like(client, target_token, {"to_user_id": str(me["id"])})

    # Now pass the target.
    response = _post_pass(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 204, response.get_data(as_text=True)

    # No new like was created.
    like_row = _like_row(me["id"], target["id"])
    assert like_row is None  # The like was from target to me, not me to target.

    # No match was created.
    from app.tests.test_like import _active_matches
    assert _active_matches(me["id"], target["id"]) == []
