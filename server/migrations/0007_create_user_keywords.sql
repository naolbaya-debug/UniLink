-- depends: 0006_create_keywords

CREATE TABLE user_keywords (
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    keyword_id int NOT NULL REFERENCES keywords(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, keyword_id)
);

-- The primary key supports lookups by user_id, but not by keyword_id alone.
CREATE INDEX user_keywords_keyword_id_idx ON user_keywords (keyword_id);
