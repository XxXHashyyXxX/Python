-- chatterd schema. Safe to run on every startup.

DO $$ BEGIN
    CREATE TYPE friendship_status AS ENUM ('pending', 'accepted', 'blocked', 'shadow_blocked');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL      PRIMARY KEY,
    username      TEXT        NOT NULL UNIQUE,
    password_hash TEXT        NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at    TIMESTAMPTZ
);

-- Relationships between two users.
--   pending / accepted:        one row per pair; user_a sent the request, user_b received it.
--   blocked / shadow_blocked:  one row per direction; user_a blocks user_b.
-- A pair can have a friendship row and block rows at the same time:
-- a shadow block keeps the friendship so the blocked user notices nothing.
CREATE TABLE IF NOT EXISTS friendships (
    id     SERIAL            PRIMARY KEY,
    user_a INTEGER           NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user_b INTEGER           NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status friendship_status NOT NULL,
    CHECK (user_a <> user_b)
);

CREATE UNIQUE INDEX IF NOT EXISTS friendships_pair_key
    ON friendships (LEAST(user_a, user_b), GREATEST(user_a, user_b))
    WHERE status IN ('pending', 'accepted');

CREATE UNIQUE INDEX IF NOT EXISTS friendships_block_key
    ON friendships (user_a, user_b)
    WHERE status IN ('blocked', 'shadow_blocked');

CREATE TABLE IF NOT EXISTS chats (
    id   SERIAL PRIMARY KEY,
    name TEXT   NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_members (
    id           SERIAL      PRIMARY KEY,
    chat_id      INTEGER     NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    user_id      INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    added_by     INTEGER     NOT NULL REFERENCES users(id),
    added_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_read_at TIMESTAMPTZ NOT NULL DEFAULT now(),  -- drives unread counts ("notifications")
    UNIQUE (chat_id, user_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id        SERIAL      PRIMARY KEY,
    chat_id   INTEGER     NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    author_id INTEGER     NOT NULL REFERENCES users(id),
    content   TEXT        NOT NULL,
    send_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS messages_chat_id_idx ON messages (chat_id, id);

CREATE TABLE IF NOT EXISTS message_reactions (
    id         SERIAL  PRIMARY KEY,
    message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    reactor_id INTEGER NOT NULL REFERENCES users(id),
    emoji      TEXT    NOT NULL,
    UNIQUE (message_id, reactor_id, emoji)
);
