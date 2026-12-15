"""Tests for saving and reading a user's 5-to-10 keyword selection."""

from app.db.query import fetch_all


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _keyword_ids(count):
    rows = fetch_all("SELECT id FROM keywords ORDER BY id LIMIT %s", (count,))
    return [row["id"] for row in rows]


def _save(client, token, keyword_ids, **extra):
    return client.post(
        "/profile/keywords",
        json={"keyword_ids": keyword_ids, **extra},
        headers=_headers(token),
    )


def _me_keyword_ids(client, token):
    response = client.get("/me", headers=_headers(token))
    assert response.status_code == 200
    return response.get_json()["keyword_ids"]


def test_save_keywords_requires_token(client):
    response = client.post("/profile/keywords", json={"keyword_ids": [1, 2, 3, 4, 5]})

    assert response.status_code == 401


def test_four_keywords_are_rejected(client, make_user):
    _, token = make_user()

    response = _save(client, token, _keyword_ids(4))

    assert response.status_code == 400
    assert response.get_json()["error"] == "keyword_count_out_of_range"


def test_five_keywords_succeed_sorted(client, make_user):
    _, token = make_user()
    ids = _keyword_ids(5)

    response = _save(client, token, list(reversed(ids)))

    assert response.status_code == 200
    assert response.get_json() == {"keyword_ids": ids}
    assert _me_keyword_ids(client, token) == ids


def test_ten_keywords_succeed(client, make_user):
    _, token = make_user()
    ids = _keyword_ids(10)

    response = _save(client, token, ids)

    assert response.status_code == 200
    assert response.get_json() == {"keyword_ids": ids}


def test_eleven_keywords_are_rejected(client, make_user):
    _, token = make_user()

    response = _save(client, token, _keyword_ids(11))

    assert response.status_code == 400
    assert response.get_json()["error"] == "keyword_count_out_of_range"


def test_duplicate_keywords_are_rejected(client, make_user):
    _, token = make_user()
    ids = _keyword_ids(5)

    response = _save(client, token, [ids[0], ids[0], *ids[1:4]])

    assert response.status_code == 400
    assert response.get_json()["error"] == "duplicate_keyword_ids"


def test_unknown_id_is_rejected_without_changing_old_selection(client, make_user):
    _, token = make_user()
    old_ids = _keyword_ids(5)
    assert _save(client, token, old_ids).status_code == 200
    unknown_id = max(_keyword_ids(80)) + 1

    response = _save(client, token, [*old_ids[:4], unknown_id])

    assert response.status_code == 400
    assert response.get_json()["error"] == "unknown_keyword_id"
    assert _me_keyword_ids(client, token) == old_ids


def test_second_call_replaces_selection_completely(client, make_user):
    _, token = make_user()
    ids = _keyword_ids(10)
    first, second = ids[:5], ids[5:]

    assert _save(client, token, first).status_code == 200
    assert _save(client, token, second).status_code == 200

    assert _me_keyword_ids(client, token) == second


def test_body_user_id_is_ignored_and_other_users_selection_is_unchanged(
    client, make_user
):
    user_a, token_a = make_user(telegram_id=92001)
    user_b, token_b = make_user(telegram_id=92002)
    ids = _keyword_ids(10)
    user_a_ids, user_b_ids = ids[:5], ids[5:]
    assert _save(client, token_b, user_b_ids).status_code == 200

    response = _save(
        client,
        token_a,
        user_a_ids,
        user_id=str(user_b["id"]),
    )

    assert response.status_code == 200
    assert response.get_json() == {"keyword_ids": user_a_ids}
    assert _me_keyword_ids(client, token_a) == user_a_ids
    assert _me_keyword_ids(client, token_b) == user_b_ids
    assert str(user_a["id"]) != str(user_b["id"])


def test_non_integer_keyword_id_is_rejected(client, make_user):
    _, token = make_user()
    ids = _keyword_ids(5)

    response = _save(client, token, [*ids[:4], "not-an-integer"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_input"
