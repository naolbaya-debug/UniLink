-- Rollback for 0009_create_passes: drop the passes table and its index.

DROP INDEX IF EXISTS passes_cooldown_idx;
DROP TABLE IF EXISTS passes;
