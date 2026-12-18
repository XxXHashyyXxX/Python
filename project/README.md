# chatterd

Chat API: FastAPI + psycopg2 + Redis. JWT auth with refresh-token rotation and a Redis deny list, friends, blocks and shadow blocks, group chats, messages, reactions and unread counts.

## Run

```sh
docker compose up -d                       # postgres (db "chatterd") + redis
cp .env.example .env                       # then set JWT_SECRET
.venv/bin/pip install -r requirements.txt
.venv/bin/fastapi dev main.py
```

The schema in `app/schema.sql` is applied on startup (idempotent). Docs: http://127.0.0.1:8000/docs

## Endpoints

| Method | Path                                    | What                                                       |
|--------|-----------------------------------------|------------------------------------------------------------|
| POST   | `/auth/register`                        | `{username, password}`                                     |
| POST   | `/auth/login`                           | `{username, password}` → access + refresh                  |
| POST   | `/auth/refresh`                         | `{refresh_token}` → new pair (rotates)                     |
| POST   | `/auth/logout`                          | `{refresh_token}` → deny-lists the session                 |
| GET    | `/users?q=`                             | username prefix search                                     |
| GET    | `/users/me`                             | current user                                               |
| DELETE | `/users/me`                             | soft delete (leaves chats, drops friendships)              |
| GET    | `/friends`                              | your friends                                               |
| GET    | `/friends/requests?include_hidden=`     | incoming + outgoing requests                               |
| POST   | `/friends/requests`                     | `{username}`; accepts if they already asked you            |
| POST   | `/friends/requests/{user_id}/accept`    | accept their request                                       |
| DELETE | `/friends/{user_id}`                    | unfriend / cancel / decline                                |
| GET    | `/blocks`                               | who you blocked                                            |
| PUT    | `/blocks/{user_id}`                     | `{status: "blocked" \| "shadow_blocked"}`                  |
| DELETE | `/blocks/{user_id}`                     | unblock                                                    |
| GET    | `/chats`                                | your chats with `unread_count`, newest activity first      |
| POST   | `/chats`                                | `{name, member_ids}` (friends only)                        |
| GET    | `/chats/{id}`                           | chat + members                                             |
| PATCH  | `/chats/{id}`                           | `{name}`                                                   |
| POST   | `/chats/{id}/members`                   | `{user_id}` (a friend of yours)                            |
| DELETE | `/chats/{id}/members/me`                | leave; last one out deletes the chat                       |
| POST   | `/chats/{id}/read`                      | reset unread count                                         |
| GET    | `/chats/{id}/messages`                  | `?before_id=&limit=&include_hidden=`                       |
| POST   | `/chats/{id}/messages`                  | `{content}`                                                |
| DELETE | `/messages/{id}`                        | delete your own message                                    |
| PUT    | `/messages/{id}/reactions/{emoji}`      | react                                                      |
| DELETE | `/messages/{id}/reactions/{emoji}`      | remove reaction                                            |

All but register/login/refresh/logout need `Authorization: Bearer <access token>`.

## Blocks vs shadow blocks

When **A blocks B** (`blocked`):
- the friendship (or pending request) between them is removed
- B can't send messages to a chat where every other member blocked B (so: their DM); in a group B can still talk to everyone else
- B can't send A friend requests and doesn't find A in search
- A doesn't see B's messages and they don't count as unread

When **A shadow-blocks B** (`shadow_blocked`), nothing visibly changes for B:
- they stay friends, B can still message A, and B's friend requests go through
- for A, B's messages and requests are hidden and never count as unread, so there's no notification
- A can still read them with `?include_hidden=true` (they come back with `hidden: true`)

Unblocking makes the hidden messages visible again and they count as unread.

## Database

Based on the original snapshot, with these changes:
- foreign-key columns are plain `INTEGER` (they were `SERIAL`, so each had its own sequence)
- `messages.chat_id`: messages belong to a chat
- `message_reactions.emoji`: what the reaction is
- `chat_members.last_read_at`: used for unread counts; unique `(chat_id, user_id)`
- `friendship_status` enum: `pending`, `accepted`, `blocked`, `shadow_blocked`
- `friendships`: one friendship row per pair (`user_a` = who sent the request), one block row per direction (`user_a` = blocker), enforced by partial unique indexes

## Layout

```
main.py                         app + lifespan (pool, schema, redis)
app/config.py                   settings from env / .env
app/db.py                       psycopg2 connection pool + dependency
app/redis_client.py             redis client
app/schema.sql                  database schema
app/security.py                 bcrypt + JWT
app/denylist.py                 redis deny list
app/dependencies.py             auth dependencies (CurrentUser, ...)
app/repositories/               SQL: users, friendships, chats, messages
app/schemas/                    request/response models
app/routers/                    auth, users, friends, blocks, chats, messages
```
