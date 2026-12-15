"""Cross-route tests for the shared profile completeness rule."""

import time

import pytest

from app.config import Config
from tests.helpers import make_init_data


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_browse_excludes_four_keyword_candidate_and_includes_five(
    client, make_user
):
    _, token = make_user(
        telegram_id=94001, gender="male", nickname="Caller",
        real_name="Caller User", department="Science", keywords=5,
    )
    four, _ = make_user(
        telegram_id=94002, gender="female", nickname="Four Keywords",
        real_name="Four User", department="Arts", keywords=4,
    )
    five, _ = make_user(
        telegram_id=94003, gender="female", nickname="Five Keywords",
        real_name="Five User", department="Arts", keywords=5,
    )

    response = client.get("/browse", headers=_headers(token))

    assert response.status_code == 200
    result_ids = {candidate["id"] for candidate in response.get_json()}
    assert str(four["id"]) not in result_ids
    assert str(five["id"]) in result_ids


def test_incomplete_caller_cannot_browse(client, make_user):
    _, token = make_user(
        telegram_id=94101, gender="male", nickname="Four Keywords",
        real_name="Caller User", department="Science", keywords=4,
    )

    response = client.get("/browse", headers=_headers(token))

    assert response.status_code == 400
    assert response.get_json() == {"error": "complete_profile_first"}


@pytest.mark.parametrize(("keyword_count", "expected_complete"), [(4, False), (5, True)])
def test_me_and_telegram_login_share_completeness_result(
    client, make_user, keyword_count, expected_complete
):
    telegram_id = 94200 + keyword_count
    _, token = make_user(
        telegram_id=telegram_id, gender="female", nickname="Complete Check",
        real_name="Complete User", department="Arts", keywords=keyword_count,
    )

    me_response = client.get("/me", headers=_headers(token))
    assert me_response.status_code == 200
    me_data = me_response.get_json()
    assert me_data["keyword_count"] == keyword_count
    assert me_data["profile_complete"] is expected_complete

    init_data = make_init_data(
        Config.TELEGRAM_BOT_TOKEN,
        {"id": telegram_id, "username": f"complete_{telegram_id}"},
        int(time.time()),
    )
    auth_response = client.post("/auth/telegram", json={"init_data": init_data})

    assert auth_response.status_code == 200
    assert auth_response.get_json()["user"]["profile_complete"] is expected_complete
