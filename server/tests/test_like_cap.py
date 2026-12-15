"""Tests for the daily like cap enforced atomically in POST /like.

Covers: under-cap success, cap boundary (30th ok / 31st -> 429),
idempotent repeats not consuming quota, rejected likes not consuming quota,
midnight reset giving a fresh count, match likes still counting, and the
429 response body including resets_at.
"""

from app.db.query import fetch_all, fetch_one


def _post_like(client, token, body):
    return client.post(
        "/like",
        json=body,
        headers={"Authorization": f"Bearer {token}"},
        content_type="application/json",
    )


def _like_row(me, target):
    return fetch_one(
        "SELECT id FROM likes WHERE from_user_id = %s AND to_user_id = %s",
        (me, target),
    )


def _me(client, token):
    resp = client.get(
        "/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.get_data(as_text=True)
    return resp.get_json()


def test_under_cap_succeeds(client, make_user):
    me, token = make_user(gender="male", telegram_id=70001, nickname="Me",
                          real_name="R", department="D")
    target, _ = make_user(gender="female", telegram_id=70002, nickname="Target",
                          real_name="R", department="D")

    response = _post_like(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 200

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 29


def test_thirty_first_like_returns_429(client, make_user):
    me, token = make_user(gender="male", telegram_id=71001, nickname="Me",
                          real_name="R", department="D")
    targets = []
    for i in range(30):
        target, _ = make_user(
            gender="female", telegram_id=71100 + i, nickname=f"T{i}",
            real_name="R", department="D",
        )
        targets.append(str(target["id"]))

    for i, target_id in enumerate(targets):
        response = _post_like(client, token, {"to_user_id": target_id})
        assert response.status_code == 200, (
            f"like {i + 1} failed: {response.get_data(as_text=True)}"
        )

    extra, _ = make_user(gender="female", telegram_id=71200, nickname="Extra",
                         real_name="R", department="D")
    response = _post_like(client, token, {"to_user_id": str(extra["id"])})
    assert response.status_code == 429
    data = response.get_json()
    assert data["error"] == "daily_like_limit_reached"
    assert data["limit"] == 30
    assert "resets_at" in data

    assert _like_row(me["id"], extra["id"]) is None

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 0


def test_repeat_like_does_not_consume_quota(client, make_user):
    me, token = make_user(gender="male", telegram_id=72001, nickname="Me",
                          real_name="R", department="D")
    target, _ = make_user(gender="female", telegram_id=72002, nickname="Target",
                          real_name="R", department="D")

    r1 = _post_like(client, token, {"to_user_id": str(target["id"])})
    r2 = _post_like(client, token, {"to_user_id": str(target["id"])})
    assert r1.status_code == 200
    assert r2.status_code == 200

    rows = fetch_all(
        "SELECT id FROM likes WHERE from_user_id = %s AND to_user_id = %s",
        (me["id"], target["id"]),
    )
    assert len(rows) == 1

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 29


def test_rejected_like_does_not_consume_quota(client, make_user, db_exec):
    me, token = make_user(gender="male", telegram_id=73001, nickname="Me",
                          real_name="R", department="D")

    response = _post_like(
        client, token,
        {"to_user_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 404

    same, _ = make_user(gender="male", telegram_id=73002, nickname="Same",
                        real_name="R", department="D")
    response = _post_like(client, token, {"to_user_id": str(same["id"])})
    assert response.status_code == 404

    target, _ = make_user(gender="female", telegram_id=73003, nickname="Target",
                          real_name="R", department="D")
    db_exec(
        "INSERT INTO blocks (blocker_id, blocked_id) VALUES (%s, %s)",
        (me["id"], target["id"]),
    )
    response = _post_like(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 404

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 30


def test_reset_at_yesterday_starts_fresh(client, make_user, db_exec):
    me, token = make_user(gender="male", telegram_id=74001, nickname="Me",
                          real_name="R", department="D")
    target, _ = make_user(gender="female", telegram_id=74002, nickname="Target",
                          real_name="R", department="D")

    db_exec(
        "UPDATE users SET likes_sent_today = 29, "
        "likes_reset_at = now() - interval '1 day' WHERE id = %s",
        (me["id"],),
    )

    response = _post_like(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 200

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 29


def test_match_like_still_counts(client, make_user):
    me, token = make_user(gender="male", telegram_id=75001, nickname="Me",
                          real_name="R", department="D")
    target, target_token = make_user(gender="female", telegram_id=75002,
                                     nickname="Target", real_name="R",
                                     department="D")

    _post_like(client, target_token, {"to_user_id": str(me["id"])})

    response = _post_like(client, token, {"to_user_id": str(target["id"])})
    assert response.status_code == 200
    assert response.get_json()["matched"] is True

    me_data = _me(client, token)
    assert me_data["likes_remaining_today"] == 29