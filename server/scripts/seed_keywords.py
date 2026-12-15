"""Idempotently seed the fixed v1.1 keyword and relationship type lists."""

from pathlib import Path
import sys

from dotenv import load_dotenv

# Resolve .env before importing the application, whose config is environment based.
SERVER_DIR = Path(__file__).resolve().parents[1]
load_dotenv(SERVER_DIR / ".env")
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

KEYWORDS = (
    ("Pop", "Music"),
    ("Hip-Hop", "Music"),
    ("Rock", "Music"),
    ("Afrobeat", "Music"),
    ("R&B", "Music"),
    ("Classical", "Music"),
    ("Gospel", "Music"),
    ("Jazz", "Music"),
    ("Electronic", "Music"),
    ("Live Concerts", "Music"),
    ("Football", "Sports & Fitness"),
    ("Basketball", "Sports & Fitness"),
    ("Running", "Sports & Fitness"),
    ("Gym", "Sports & Fitness"),
    ("Swimming", "Sports & Fitness"),
    ("Volleyball", "Sports & Fitness"),
    ("Hiking", "Sports & Fitness"),
    ("Yoga", "Sports & Fitness"),
    ("Table Tennis", "Sports & Fitness"),
    ("Cycling", "Sports & Fitness"),
    ("Coffee", "Food & Drink"),
    ("Tea", "Food & Drink"),
    ("Street Food", "Food & Drink"),
    ("Baking", "Food & Drink"),
    ("Cooking", "Food & Drink"),
    ("Vegetarian", "Food & Drink"),
    ("Spicy Food", "Food & Drink"),
    ("Desserts", "Food & Drink"),
    ("Traditional Dishes", "Food & Drink"),
    ("Fast Food", "Food & Drink"),
    ("Movies", "Entertainment"),
    ("Series", "Entertainment"),
    ("Anime", "Entertainment"),
    ("Stand-up Comedy", "Entertainment"),
    ("Gaming", "Entertainment"),
    ("Podcasts", "Entertainment"),
    ("Reading", "Entertainment"),
    ("Theatre", "Entertainment"),
    ("Board Games", "Entertainment"),
    ("Reality TV", "Entertainment"),
    ("Drawing", "Arts & Creativity"),
    ("Photography", "Arts & Creativity"),
    ("Writing", "Arts & Creativity"),
    ("Poetry", "Arts & Creativity"),
    ("Fashion", "Arts & Creativity"),
    ("Design", "Arts & Creativity"),
    ("Dancing", "Arts & Creativity"),
    ("Singing", "Arts & Creativity"),
    ("Crafts", "Arts & Creativity"),
    ("Filmmaking", "Arts & Creativity"),
    ("Research", "Academic & Career"),
    ("Coding", "Academic & Career"),
    ("Entrepreneurship", "Academic & Career"),
    ("Public Speaking", "Academic & Career"),
    ("Debate", "Academic & Career"),
    ("Languages", "Academic & Career"),
    ("Medicine", "Academic & Career"),
    ("Engineering", "Academic & Career"),
    ("Business", "Academic & Career"),
    ("Study Groups", "Academic & Career"),
    ("Faith", "Lifestyle & Values"),
    ("Travel", "Lifestyle & Values"),
    ("Minimalism", "Lifestyle & Values"),
    ("Sustainability", "Lifestyle & Values"),
    ("Family", "Lifestyle & Values"),
    ("Early Mornings", "Lifestyle & Values"),
    ("Night Owl", "Lifestyle & Values"),
    ("Self-Improvement", "Lifestyle & Values"),
    ("Nature", "Lifestyle & Values"),
    ("Volunteering", "Lifestyle & Values"),
    ("Parties", "Social"),
    ("Quiet Nights In", "Social"),
    ("Meeting New People", "Social"),
    ("Deep Conversations", "Social"),
    ("Group Hangouts", "Social"),
    ("Campus Clubs", "Social"),
    ("Road Trips", "Social"),
    ("Spontaneous Plans", "Social"),
    ("Pets", "Social"),
    ("Board Game Nights", "Social"),
)

RELATIONSHIP_TYPES = (
    "Long-term relationship",
    "Marriage-minded",
    "Dating, seeing where it goes",
    "Friends first",
    "Making friends",
    "Not sure yet",
    "Prefer not to say",
)


def seed_keywords(conn):
    """Insert fixed keywords and relationship types, returning inserted/total counts.

    The caller owns the connection transaction. Conflicts are intentionally
    ignored so this function can be run repeatedly without changing existing
    rows or relationship type sort order.
    """
    inserted_keywords = 0
    inserted_relationship_types = 0

    with conn.cursor() as cursor:
        for name, category in KEYWORDS:
            cursor.execute(
                """
                INSERT INTO keywords (name, category)
                VALUES (%s, %s)
                ON CONFLICT (name, category) DO NOTHING
                RETURNING id
                """,
                (name, category),
            )
            inserted_keywords += cursor.rowcount

        for sort_order, name in enumerate(RELATIONSHIP_TYPES, start=1):
            cursor.execute(
                """
                INSERT INTO relationship_types (name, sort_order)
                VALUES (%s, %s)
                ON CONFLICT (name) DO NOTHING
                RETURNING id
                """,
                (name, sort_order),
            )
            inserted_relationship_types += cursor.rowcount

        cursor.execute("SELECT count(*) FROM keywords")
        total_keywords = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM relationship_types")
        total_relationship_types = cursor.fetchone()[0]

    return {
        "keywords": {
            "inserted": inserted_keywords,
            "total": total_keywords,
        },
        "relationship_types": {
            "inserted": inserted_relationship_types,
            "total": total_relationship_types,
        },
    }


def main():
    from app import create_app
    from app.db.pool import close_pool, get_pool

    create_app()
    try:
        with get_pool().connection() as conn:
            with conn.transaction():
                counts = seed_keywords(conn)
        for table, result in counts.items():
            print(
                f"{table}: inserted {result['inserted']}; "
                f"total {result['total']}"
            )
    finally:
        close_pool()


if __name__ == "__main__":
    main()
