"""Tests for the authenticated fixed keyword catalogue endpoint."""


def test_keywords_requires_token(client):
    response = client.get("/keywords")

    assert response.status_code == 401


def test_keywords_returns_all_categories_and_keywords(client, make_user):
    _, token = make_user()

    response = client.get(
        "/keywords", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    categories = response.get_json()["categories"]
    assert len(categories) == 8
    assert sum(len(category["keywords"]) for category in categories) == 80
    assert [category["category"] for category in categories] == sorted(
        category["category"] for category in categories
    )
    for category in categories:
        names = [keyword["name"] for keyword in category["keywords"]]
        assert names == sorted(names)
        assert all(set(keyword) == {"id", "name"} for keyword in category["keywords"])


def test_keyword_order_is_stable_between_calls(client, make_user):
    _, token = make_user()
    headers = {"Authorization": f"Bearer {token}"}

    first = client.get("/keywords", headers=headers)
    second = client.get("/keywords", headers=headers)

    assert first.status_code == second.status_code == 200
    assert first.get_json() == second.get_json()
