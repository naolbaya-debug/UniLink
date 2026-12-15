-- Store the camera profile picture separately from the photo revealed on a match.
ALTER TABLE users ADD COLUMN profile_photo_public_id text;
ALTER TABLE users ADD COLUMN account_photo_public_id text;

-- Preserve existing users' single photo in both roles during the transition.
UPDATE users
SET profile_photo_public_id = photo_public_id,
    account_photo_public_id = photo_public_id
WHERE photo_public_id IS NOT NULL;
