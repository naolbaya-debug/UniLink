-- depends: 0007_create_user_keywords

CREATE TABLE relationship_types (
    id serial PRIMARY KEY,
    name text NOT NULL UNIQUE,
    sort_order int NOT NULL
);

ALTER TABLE users
    ADD COLUMN relationship_type_id int
    REFERENCES relationship_types(id) ON DELETE SET NULL;
