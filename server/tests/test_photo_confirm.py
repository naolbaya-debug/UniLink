"""Tests for authenticated Cloudinary photo confirmation."""

import pytest
from cloudinary.exceptions import NotFound

import app.routes.photo as photo_route
from app.db.query import fetch_one


@pytest.fixture
def cloudinary_mocks(monkeypatch):
    calls = {"resource": [], "destroy": []}

    def resource(public_id, **kwargs):
        calls["resource"].append((public_id, kwargs))
        return {"public_id": public_id}

    def destroy(public_id, **kwargs):
        calls["destroy"].append((public_id, kwargs))
        return {"result": "ok"}

    monkeypatch.setattr(photo_route.cloudinary.api, "resource", resource)
    monkeypatch.setattr(photo_route.cloudinary.uploader, "destroy", destroy)
    return calls


def _confirm(client, token, public_id):
    return client.post(
        "/photo/confirm",
        json={"public_id": public_id},
        headers={"Authorization": f"Bearer {token}"},
    )


def test_confirm_saves_own_folder_asset(client, make_user, cloudinary_mocks):
    user, token = make_user(telegram_id=7102001)
    public_id = f"unilink/users/{user['id']}/photo_1"

    response = _confirm(client, token, public_id)

    assert response.status_code == 200
    assert response.get_json() == {"photo_set": True}
    row = fetch_one(
        "SELECT photo_public_id FROM users WHERE id = %s::uuid", (user["id"],)
    )
    assert row["photo_public_id"] == public_id
    assert cloudinary_mocks["resource"] == [
        (public_id, {"type": "authenticated"})
    ]


@pytest.mark.parametrize(
    "public_id",
    [
        "unilink/users/not-the-caller/photo_1",
        "photo_1",
        "unilink/users/{user_id}/../other/photo_1",
    ],
)
def test_confirm_rejects_ids_outside_caller_folder(
    client, make_user, cloudinary_mocks, public_id
):
    user, token = make_user(telegram_id=7102002)
    candidate = public_id.replace("{user_id}", str(user["id"]))

    response = _confirm(client, token, candidate)

    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_public_id"}
    assert cloudinary_mocks["resource"] == []


def test_confirm_rejects_another_users_folder(client, make_user, cloudinary_mocks):
    user, token = make_user(telegram_id=7102003)
    other, _ = make_user(telegram_id=7102004)

    response = _confirm(
        client, token, f"unilink/users/{other['id']}/photo_1"
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_public_id"}
    assert cloudinary_mocks["resource"] == []


def test_confirm_rejects_public_id_longer_than_200_characters(
    client, make_user, cloudinary_mocks
):
    user, token = make_user(telegram_id=7102008)
    prefix = f"unilink/users/{user['id']}/"
    public_id = prefix + ("a" * (200 - len(prefix) + 1))

    response = _confirm(client, token, public_id)

    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_public_id"}
    assert cloudinary_mocks["resource"] == []


def test_confirm_rejects_missing_asset(client, make_user, cloudinary_mocks, monkeypatch):
    user, token = make_user(telegram_id=7102005)

    def missing_resource(public_id, **kwargs):
        raise NotFound("missing")

    monkeypatch.setattr(photo_route.cloudinary.api, "resource", missing_resource)
    response = _confirm(client, token, f"unilink/users/{user['id']}/missing")

    assert response.status_code == 400
    assert response.get_json() == {"error": "photo_not_found"}


def test_confirm_replacement_deletes_previous_asset(
    client, make_user, cloudinary_mocks
):
    old_id = "unilink/users/old-owner/old_photo"
    user, token = make_user(telegram_id=7102006, photo_public_id=old_id)
    new_id = f"unilink/users/{user['id']}/new_photo"

    response = _confirm(client, token, new_id)

    assert response.status_code == 200
    assert cloudinary_mocks["destroy"] == [
        (old_id, {"type": "authenticated", "invalidate": True})
    ]
    assert fetch_one(
        "SELECT photo_public_id FROM users WHERE id = %s::uuid", (user["id"],)
    )["photo_public_id"] == new_id


def test_confirm_succeeds_if_old_asset_deletion_fails(
    client, make_user, monkeypatch
):
    old_id = "unilink/users/old-owner/old_photo"
    user, token = make_user(telegram_id=7102007, photo_public_id=old_id)
    new_id = f"unilink/users/{user['id']}/new_photo"
    monkeypatch.setattr(
        photo_route.cloudinary.api, "resource", lambda public_id, **kwargs: {}
    )

    def failed_destroy(public_id, **kwargs):
        raise RuntimeError("Cloudinary unavailable")

    monkeypatch.setattr(photo_route.cloudinary.uploader, "destroy", failed_destroy)
    response = _confirm(client, token, new_id)

    assert response.status_code == 200
    assert response.get_json() == {"photo_set": True}
    assert fetch_one(
        "SELECT photo_public_id FROM users WHERE id = %s::uuid", (user["id"],)
    )["photo_public_id"] == new_id


def test_confirm_requires_token(client, cloudinary_mocks):
    response = client.post(
        "/photo/confirm", json={"public_id": "unilink/users/a/photo_1"}
    )

    assert response.status_code == 401
    assert cloudinary_mocks["resource"] == []
