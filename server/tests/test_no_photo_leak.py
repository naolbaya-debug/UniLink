"""Cross-route regression test for private Cloudinary photo identifiers."""

import json
import time

import app.routes.photo as photo_route
import app.services.cloudinary_service as cloudinary_service
from app.config import Config
from app.db.query import fetch_one
from tests.helpers import make_init_data


def test_private_photo_id_is_not_returned_by_api_routes(
    client, make_user, db_exec, monkeypatch
):
    user_a, _ = make_user(
        telegram_id=7300001, gender="male", nickname="Alice",
        real_name="User A", department="CS",
    )
    user_b, _ = make_user(
        telegram_id=7300002, gender="female", nickname="Bobby",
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
    match_id = fetch_one(
        "SELECT id FROM matches WHERE user_a_id = %s AND user_b_id = %s",
        (user_a["id"], user_b["id"]),
    )["id"]

    # Cloudinary's network APIs are never called by this regression test.
    monkeypatch.setattr(
        photo_route.cloudinary.api,
        "resource",
        lambda public_id, **kwargs: {"public_id": public_id},
    )
    monkeypatch.setattr(
        photo_route.cloudinary.uploader,
        "destroy",
        lambda public_id, **kwargs: {"result": "ok"},
    )

    # The public ID is part of Cloudinary's signed URL path by design. Keep it
    # confined to photo_url; every other response field and route omits it.
    def signed_url(public_id, **kwargs):
        return (
            "https://res.cloudinary.com/test-cloud/image/authenticated/"
            "s--signed123--/c_limit,w_800,q_auto,f_auto/v1/"
            f"{public_id}.jpg",
            {},
        )

    monkeypatch.setattr(
        cloudinary_service.cloudinary.utils, "cloudinary_url", signed_url
    )

    auth_date = int(time.time())
    init_data = make_init_data(
        Config.TELEGRAM_BOT_TOKEN,
        {"id": user_a["telegram_id"], "username": "user_7300001"},
        auth_date,
    )
    auth_response = client.post("/auth/telegram", json={"init_data": init_data})
    assert auth_response.status_code == 200
    auth_data = auth_response.get_json()
    assert auth_data["user"]["profile_complete"] is True
    token = auth_data["token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_response = client.get("/me", headers=headers)
    browse_response = client.get("/browse", headers=headers)
    matches_response = client.get("/matches", headers=headers)
    match_profile_response = client.get(
        f"/match/{match_id}/profile", headers=headers
    )
    confirm_response = client.post(
        "/photo/confirm", json={"public_id": photo_a}, headers=headers
    )
    assert confirm_response.status_code == 200

    responses = {
        "auth": auth_response,
        "me": me_response,
        "browse": browse_response,
        "matches": matches_response,
        "match_profile": match_profile_response,
        "photo_confirm": confirm_response,
    }
    for name, response in responses.items():
        assert response.status_code == 200, (name, response.get_data(as_text=True))
        text = response.get_data(as_text=True)
        assert "photo_public_id" not in text
        if name != "match_profile":
            assert "unilink/users/" not in text
            assert "res.cloudinary.com" not in text

    assert me_response.get_json()["has_photo"] is True

    match_data = match_profile_response.get_json()
    assert "res.cloudinary.com" in match_data["photo_url"]
    assert photo_b in match_data["photo_url"]
    assert "unilink/users/" not in json.dumps(
        {key: value for key, value in match_data.items() if key != "photo_url"}
    )
