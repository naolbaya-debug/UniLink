"""Tests for shared-interest browse ordering and keyword privacy."""

from datetime import datetime, timedelta, timezone

from app.db.query import fetch_all


def _browse(client, token):
    return client.get("/browse", headers={"Authorization": f"Bearer {token}"})


def _insert_keywords(db_exec, user, keyword_ids):
    for keyword_id in keyword_ids:
        db_exec(
            "INSERT INTO user_keywords (user_id, keyword_id) VALUES (%s, %s)",
            (user["id"], keyword_id),
        )


def _keyword_rows():
    return fetch_all("SELECT id, name FROM keywords ORDER BY id")


def _candidate_ids(response):
    return [candidate["id"] for candidate in response.get_json()]


def test_candidates_rank_by_overlap_and_only_return_shared_names(
    client, make_user, db_exec
):
    caller, token = make_user(
        telegram_id=93001, gender="male", nickname="Caller",
        real_name="Caller", department="Science", keywords=0,
    )
    keywords = _keyword_rows()
    caller_ids = [row["id"] for row in keywords[:5]]
    _insert_keywords(db_exec, caller, caller_ids)

    four, _ = make_user(
        telegram_id=93002, gender="female", nickname="Four",
        real_name="Four User", department="Arts", keywords=0,
    )
    two, _ = make_user(
        telegram_id=93003, gender="female", nickname="Two",
        real_name="Two User", department="Arts", keywords=0,
    )
    zero, _ = make_user(
        telegram_id=93004, gender="female", nickname="Zero",
        real_name="Zero User", department="Arts", keywords=0,
    )
    _insert_keywords(db_exec, four, [*caller_ids[:4], keywords[5]["id"]])
    _insert_keywords(db_exec, two, [*caller_ids[:2], *[row["id"] for row in keywords[5:8]]])
    _insert_keywords(db_exec, zero, [row["id"] for row in keywords[5:10]])

    response = _browse(client, token)

    assert response.status_code == 200
    candidates = response.get_json()
    assert _candidate_ids(response) == [str(four["id"]), str(two["id"]), str(zero["id"])]
    by_id = {candidate["id"]: candidate for candidate in candidates}
    expected_four_names = sorted(row["name"] for row in keywords[:4])
    expected_two_names = sorted(row["name"] for row in keywords[:2])
    assert by_id[str(four["id"])]["shared_count"] == 4
    assert by_id[str(four["id"])]["shared_keywords"] == expected_four_names
    assert keywords[5]["name"] not in by_id[str(four["id"])]["shared_keywords"]
    assert by_id[str(two["id"])]["shared_count"] == 2
    assert by_id[str(two["id"])]["shared_keywords"] == expected_two_names
    assert keywords[6]["name"] not in by_id[str(two["id"])]["shared_keywords"]
    assert by_id[str(zero["id"])]["shared_count"] == 0
    assert by_id[str(zero["id"])]["shared_keywords"] == []


def test_equal_overlap_orders_newest_first(client, make_user, db_exec):
    caller, token = make_user(
        telegram_id=93101, gender="male", nickname="Caller",
        real_name="Caller", department="Science", keywords=0,
    )
    all_keywords = [row["id"] for row in _keyword_rows()]
    keyword_ids = all_keywords[:5]
    _insert_keywords(db_exec, caller, keyword_ids)
    older, _ = make_user(
        telegram_id=93102, gender="female", nickname="Older",
        real_name="Older User", department="Arts", keywords=0,
    )
    newer, _ = make_user(
        telegram_id=93103, gender="female", nickname="Newer",
        real_name="Newer User", department="Arts", keywords=0,
    )
    _insert_keywords(db_exec, older, [keyword_ids[0], *all_keywords[5:9]])
    _insert_keywords(db_exec, newer, [keyword_ids[0], *all_keywords[9:13]])
    now = datetime.now(timezone.utc)
    db_exec("UPDATE users SET created_at = %s WHERE id = %s", (now - timedelta(days=1), older["id"]))
    db_exec("UPDATE users SET created_at = %s WHERE id = %s", (now, newer["id"]))

    response = _browse(client, token)

    assert response.status_code == 200
    assert _candidate_ids(response) == [str(newer["id"]), str(older["id"])]


def test_caller_with_no_keywords_is_incomplete_for_browse(
    client, make_user, db_exec
):
    _, token = make_user(
        telegram_id=93201, gender="male", nickname="No Keywords",
        real_name="Caller", department="Science", keywords=0,
    )
    response = _browse(client, token)

    assert response.status_code == 400
    assert response.get_json() == {"error": "complete_profile_first"}


def test_all_existing_browse_exclusions_still_apply(client, make_user, db_exec):
    caller, token = make_user(
        telegram_id=93301, gender="male", nickname="Caller",
        real_name="Caller", department="Science",
    )
    visible, _ = make_user(
        telegram_id=93302, gender="female", nickname="Visible",
        real_name="Visible User", department="Arts",
    )
    liked, _ = make_user(
        telegram_id=93303, gender="female", nickname="Liked",
        real_name="Liked User", department="Arts",
    )
    blocked, _ = make_user(
        telegram_id=93304, gender="female", nickname="Blocked",
        real_name="Blocked User", department="Arts",
    )
    reported, _ = make_user(
        telegram_id=93305, gender="female", nickname="Reported",
        real_name="Reported User", department="Arts",
    )
    matched, _ = make_user(
        telegram_id=93306, gender="female", nickname="Matched",
        real_name="Matched User", department="Arts",
    )
    banned, _ = make_user(
        telegram_id=93307, gender="female", nickname="Banned",
        real_name="Banned User", department="Arts", status="banned",
    )
    same_gender, _ = make_user(
        telegram_id=93308, gender="male", nickname="Same Gender",
        real_name="Same Gender User", department="Science",
    )

    db_exec(
        "INSERT INTO likes (from_user_id, to_user_id) VALUES (%s, %s)",
        (caller["id"], liked["id"]),
    )
    db_exec(
        "INSERT INTO blocks (blocker_id, blocked_id) VALUES (%s, %s)",
        (caller["id"], blocked["id"]),
    )
    db_exec(
        "INSERT INTO reports (reporter_id, reported_id, reason) VALUES (%s, %s, %s)",
        (caller["id"], reported["id"], "test"),
    )
    db_exec(
        "INSERT INTO matches (user_a_id, user_b_id, matched_at, unmatched_at) "
        "VALUES (%s, %s, now(), NULL)",
        (caller["id"], matched["id"]),
    )

    response = _browse(client, token)

    assert response.status_code == 200
    result_ids = set(_candidate_ids(response))
    assert result_ids == {str(visible["id"])}
    for excluded in (liked, blocked, reported, matched, banned, same_gender):
        assert str(excluded["id"]) not in result_ids
