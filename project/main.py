from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db, redis_client
from app.routers import auth, blocks, chats, friends, messages, users


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_pool()
    db.apply_schema()
    redis_client.init_redis()
    yield
    redis_client.close_redis()
    db.close_pool()


app = FastAPI(title="chatterd", lifespan=lifespan)

for module in (auth, users, friends, blocks, chats, messages):
    app.include_router(module.router)
