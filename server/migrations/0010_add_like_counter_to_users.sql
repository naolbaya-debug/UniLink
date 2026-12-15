-- depends: 0009_split_profile_and_account_photos

ALTER TABLE users
    ADD COLUMN likes_sent_today int NOT NULL DEFAULT 0
        CHECK (likes_sent_today >= 0),
    ADD COLUMN likes_reset_at timestamptz NOT NULL DEFAULT now();