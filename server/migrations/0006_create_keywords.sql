-- depends: 0005_add_photo_to_users

CREATE TABLE keywords (
    id serial PRIMARY KEY,
    name text NOT NULL,
    category text NOT NULL,
    UNIQUE (name, category)
);
