#!/usrenv/bin/python3
"""Concurrency load test for the daily like cap under gunicorn.

Run the server like production against the test database (NOT flask run):

    DATABASE_URL=postgres://unilink_app:@localhost:5432/unilink_test \
    JWT_SECRET=<same-secret-as-server> \
    LIKES_PER_DAY=30 \
    gunicorn -w 4 --threads 2 -b 127.0.0.1:8000 'wsgi:app'

Then, in another terminal:

    python scripts/load_cap.py

What the script does:
  * Inserts one male liker and 40 female targets (opposite gender,
    complete profiles) directly into the test database.
  * Signs a JWT for every user (same HS256 secret the server verifies).
  * Scenario A: fires 40 POST /like requests at the same instant using
    ThreadPoolExecutor + a threading.Barrier so they start together.
    Asserts exactly LIKES_PER_DAY responses are 200, the rest are 429,
    the likes table has exactly LIKES_PER_DAY rows for the liker,
    users.likes_sent_today equals LIKES_PER_DAY, and zero 5xx responses.
  * Scenario B: fires 35 POST /like requests at the same instant.
    Asserts exactly LIKES_PER_DAY responses are 200, the rest are 429,
    the likes table has exactly LIKES_PER_DAY rows for the liker,
    and zero 5xx responses.

Run this script five times in a row; it must pass every time.
"""

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import jwt
import psycopg
from psycopg.rows import dict_row

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
JWT_SECRET = os.environ.get(
    "JWT_SECRET",
    "37d5e9e64b034846d53c366bca3d06b746d9f4efe922801129e268a2c1cb81d3",
)
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgres://unilink_app:@localhost:5432/unilink_test",
)
LIKES_PER_DAY_DEFAULT = 30
NUM_TARGETS = 40
BARRIER_TIMEOUT = 10


def sign_token(user_id):
    """Sign a JWT identical in shape to the one the auth route issues
    (sub, iat, exp; verify_token requires exp and sub)."""
    now = int(time.time())
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + 60 * 60,  # 1 hour
    }
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def setup_db():
    """Insert one male liker and 40 female targets with 0 pre-existing likes."""
    liker_id = None
    target_ids = []
    with psycopg.connect(TEST_DB_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            # Full cleanup: delete all users and their likes
            cur.execute("DELETE FROM likes")
            cur.execute("DELETE FROM users")
            cur.execute(
                """
                INSERT INTO users
                    (telegram_id, telegram_username, nickname, gender, real_name, department)
                VALUES
                    (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (800000, "cap_liker", "Cap Liker", "male", "R", "D"),
            )
            liker_id = str(cur.fetchone()["id"])

            for i in range(NUM_TARGETS):
                cur.execute(
                    """
                    INSERT INTO users
                        (telegram_id, telegram_username, nickname, gender, real_name, department)
                    VALUES
                        (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        800100 + i,
                        f"cap_target_{i}",
                        f"Target{i:03d}",
                        "female",
                        "R",
                        "D",
                    ),
                )
                target_ids.append(str(cur.fetchone()["id"]))
        conn.commit()
    return liker_id, target_ids


def fire_like(url, token, to_user_id, barrier=None):
    """Fire a single POST /like; return the HTTP status code (int).

    If ``barrier`` is given, wait on it before sending so requests start
    at approximately the same instant.
    """
    if barrier is not None:
        barrier.wait(timeout=BARRIER_TIMEOUT)

    body = json.dumps({"to_user_id": to_user_id}).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req) as resp:
            return resp.status
    except HTTPError as exc:
        return exc.code


def assert_invariants_scenario_a(liker_id, likes_per_day):
    """Check scenario A database state after all requests."""
    with psycopg.connect(TEST_DB_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT count(*) AS n FROM likes WHERE from_user_id = %s::uuid",
                (liker_id,),
            )
            n_likes = cur.fetchone()["n"]
            assert n_likes == likes_per_day, (
                f"scenario A: expected {likes_per_day} likes rows, got {n_likes}"
            )

            cur.execute(
                "SELECT likes_sent_today FROM users WHERE id = %s::uuid",
                (liker_id,),
            )
            row = cur.fetchone()
            assert row["likes_sent_today"] == likes_per_day, (
                f"scenario A: expected likes_sent_today={likes_per_day}, got {row['likes_sent_today']}"
            )


def assert_invariants_scenario_b(liker_id, likes_per_day):
    """Check scenario B database state after all requests."""
    with psycopg.connect(TEST_DB_URL) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT count(*) AS n FROM likes WHERE from_user_id = %s::uuid",
                (liker_id,),
            )
            n_likes = cur.fetchone()["n"]
            assert n_likes == likes_per_day, (
                f"scenario B: expected {likes_per_day} likes rows, got {n_likes}"
            )

            cur.execute(
                "SELECT likes_sent_today FROM users WHERE id = %s::uuid",
                (liker_id,),
            )
            row = cur.fetchone()
            assert row["likes_sent_today"] == likes_per_day, (
                f"scenario B: expected likes_sent_today={likes_per_day}, got {row['likes_sent_today']}"
            )


def run_scenario_a(liker_id, target_ids, liker_token, likes_per_day):
    """Fire 40 likes at once; assert cap behavior (30 succeed, 10 get 429)."""
    statuses = []
    barrier = threading.Barrier(NUM_TARGETS)
    with ThreadPoolExecutor(max_workers=NUM_TARGETS) as ex:
        futures = []
        for i in range(NUM_TARGETS):
            futures.append(
                ex.submit(
                    fire_like,
                    f"{BASE_URL}/like",
                    liker_token,
                    target_ids[i],
                    barrier,
                )
            )
        for fut in as_completed(futures):
            statuses.append(fut.result())

    n_200 = sum(1 for s in statuses if s == 200)
    n_429 = sum(1 for s in statuses if s == 429)
    n_5xx = sum(1 for s in statuses if s >= 500)

    assert n_200 == likes_per_day, (
        f"scenario A: expected {likes_per_day} 200 responses, got {n_200}"
    )
    assert n_429 == NUM_TARGETS - likes_per_day, (
        f"scenario A: expected {NUM_TARGETS - likes_per_day} 429 responses, got {n_429}"
    )
    assert n_5xx == 0, f"scenario A: got {n_5xx} 5xx responses: {statuses[:10]}"

    assert_invariants_scenario_a(liker_id, likes_per_day)

    print(
        f"Scenario A PASS: {n_200} x 200, {n_429} x 429, {n_5xx} x 5xx, "
        f"likes_sent_today={likes_per_day}"
    )


def run_scenario_b(liker_id, target_ids, liker_token, likes_per_day):
    """Fire 35 likes at once; assert cap behavior (30 succeed, 5 get 429)."""
    statuses = []
    barrier = threading.Barrier(35)
    with ThreadPoolExecutor(max_workers=35) as ex:
        futures = []
        for i in range(35):
            futures.append(
                ex.submit(
                    fire_like,
                    f"{BASE_URL}/like",
                    liker_token,
                    target_ids[i],
                    barrier,
                )
            )
        for fut in as_completed(futures):
            statuses.append(fut.result())

    n_200 = sum(1 for s in statuses if s == 200)
    n_429 = sum(1 for s in statuses if s == 429)
    n_5xx = sum(1 for s in statuses if s >= 500)

    assert n_200 == likes_per_day, (
        f"scenario B: expected {likes_per_day} 200 responses, got {n_200}"
    )
    assert n_429 == 35 - likes_per_day, (
        f"scenario B: expected {35 - likes_per_day} 429 responses, got {n_429}"
    )
    assert n_5xx == 0, f"scenario B: got {n_5xx} 5xx responses: {statuses[:10]}"

    assert_invariants_scenario_b(liker_id, likes_per_day)

    print(f"Scenario B PASS: {n_200} x 200, {n_429} x 429, zero 5xx")


def main():
    print(f"Setting up users in {TEST_DB_URL} ...")
    liker_id, target_ids = setup_db()
    liker_token = sign_token(liker_id)

    likes_per_day = int(os.environ.get("LIKES_PER_DAY", str(LIKES_PER_DAY_DEFAULT)))

    print(f"Running scenario A (LIKES_PER_DAY={likes_per_day}) ...")
    run_scenario_a(liker_id, target_ids, liker_token, likes_per_day)

    print("Running scenario B (35 likes at once, cap at 30) ...")
    run_scenario_b(liker_id, target_ids, liker_token, likes_per_day)

    print("ALL CAP CONCURRENCY TESTS PASSED")


if __name__ == "__main__":
    main()
