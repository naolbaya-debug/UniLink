-- Rollback for 0010_add_like_counter_to_users: remove the daily like counter columns.
ALTER TABLE users DROP COLUMN likes_reset_at;
ALTER TABLE users DROP COLUMN likes_sent_today;