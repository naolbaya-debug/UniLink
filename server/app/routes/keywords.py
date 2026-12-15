"""Read-only keyword catalogue for the authenticated interest picker."""

from flask import Blueprint, jsonify

from app.auth.decorators import require_auth
from app.db.query import fetch_all

keywords = Blueprint("keywords", __name__)


@keywords.get("/keywords")
@require_auth
def list_keywords():
    """Return the fixed keyword catalogue grouped and ordered by category."""
    rows = fetch_all(
        """
        SELECT id, name, category
        FROM keywords
        ORDER BY category, name
        """
    )

    grouped = {}
    for row in rows:
        category = row["category"]
        grouped.setdefault(category, []).append(
            {"id": row["id"], "name": row["name"]}
        )

    return jsonify({
        "categories": [
            {"category": category, "keywords": items}
            for category, items in grouped.items()
        ]
    }), 200
