"""Tests for match-gated signed photo delivery."""

import re

import pytest

import app.services.cloudinary_service as cloudinary_service
from app.db.query import fetch_one


@pytest.fixture
def signed_url_mock(monkeypatch):
    calls = []

    def cloudinary_url(public_id, **kwargs):
        calls.append((public_id, kwargs))
        url = (
            "https://res.cloudinary.com/test-cloud/image/authenticated/"
            "s--abcd1234--/c_limit,w_800,q_auto,f_auto/v1/"
            f"{public_id}.jpg"
        )
        return url, {}

    monkeypatch.setattr(
        cloudinary_service.cloudinary.utils, "cloudinary_url", cloudinary_url
    )
    return calls


def _active_pair(make_user, db_exec, telegram_id=7200000):
    user_a, token_a = make_user(
        telegram_id=telegram_id, gender="male", nickname="Alice",
        real_name="User A", department="CS",
    )
    user_b, token_b = make_user(
        telegram_id=telegram_id + 1, gender="female", nickname="Bobby",
        real_name="User B", department="Math",
    )
    photo_a = f"unilink/users/{user_a['id']}/photo_a"
    photo_b = f"unilink/users/{user_b['id']}/photo_b"
    db_exec(
        "UPDATE users SET photo_public_id = %s WHERE id = %s",
        (photo_a, user_a["id"]),
    )
    db_exec(
        "UPDATE users SET photo_public_id = %s WHERE id = %s",
        (photo_b, user_b["id"]),
    )
    db_exec(
        "INSERT INTO matches (user_a_id, user_b_id, matched_at, unmatched_at) "
        "VALUES (%s, %s, now(), NULL)",
        (user_a["id"], user_b["id"]),
    )
    match_row = fetch_one(
        "SELECT id FROM matches WHERE user_a_id = %s AND user_b_id = %s",
        (user_a["id"], user_b["id"]),
    )
    return user_a, token_a, user_b, token_b, match_row["id"], photo_b


def _profile(client, token, match_id):
    return client.get(
        f"/match/{match_id}/profile",
        headers={"Authorization": f"Bearer {token}"},
    )


def test_participant_gets_signed_authenticated_photo_url(
    client, make_user, db_exec, signed_url_mock
):
    _, token_a, _, _, match_id, photo_b = _active_pair(
        make_user, db_exec
    )

    response = _profile(client, token_a, match_id)

    assert response.status_code == 200
    photo_url = response.get_json()["photo_url"]
    assert "/authenticated/" in photo_url
    assert re.search(r"/s--[A-Za-z0-9_-]+--/", photo_url)
    assert photo_b in photo_url
    assert signed_url_mock == [
        (
            photo_b,
            {
                "type": "authenticated",
                "sign_url": True,
                "secure": True,
                "transformation": {
                    "width": 800,
                    "crop": "limit",
                    "quality": "auto",
                    "fetch_format": "auto",
                },
            },
        )
    ]


def test_nonparticipant_cannot_get_photo_url(
    client, make_user, db_exec, signed_url_mock
):
    _, _, _, _, match_id, _ = _active_pair(make_user, db_exec, telegram_id=7200010)
    _, stranger_token = make_user(
        telegram_id=7200012, gender="male", nickname="Stranger",
        real_name="Stranger", department="Law",
    )

    response = _profile(client, stranger_token, match_id)

    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}
    assert signed_url_mock == []


def test_unmatched_user_cannot_get_photo_url(
    client, make_user, db_exec, signed_url_mock
):
    _, token_a, _, _, match_id, _ = _active_pair(
        make_user, db_exec, telegram_id=7200020
    )
    unmatched = client.post(
        "/unmatch",
        json={"match_id": str(match_id)},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert unmatched.status_code == 204

    response = _profile(client, token_a, match_id)

    assert response.status_code == 404
    assert response.get_json() == {"error": "not_found"}
    assert signed_url_mock == []


def test_matched_user_without_photo_gets_null_url(
    client, make_user, db_exec, signed_url_mock
):
    _, token_a, user_b, _, match_id, _ = _active_pair(
        make_user, db_exec, telegram_id=7200030
    )
    db_exec(
        "UPDATE users SET photo_public_id = NULL WHERE id = %s",
        (user_b["id"],),
    )

    response = _profile(client, token_a, match_id)

    assert response.status_code == 200
    assert response.get_json()["photo_url"] is None
    assert signed_url_mock == []


def test_signed_url_helper_returns_only_url_and_uses_required_options(
    signed_url_mock,
):
    public_id = "unilink/users/user/photo"

    result = cloudinary_service.build_signed_photo_url(public_id)

    assert isinstance(result, str)
    assert result.startswith("https://res.cloudinary.com/")
    assert signed_url_mock[0][0] == public_id
