from datetime import datetime

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class ReactionOut(BaseModel):
    emoji: str
    count: int
    me: bool  # you reacted with this emoji


class MessageOut(BaseModel):
    id: int
    chat_id: int
    author_id: int
    author_username: str
    content: str
    send_at: datetime
    hidden: bool  # you blocked the author; only returned with include_hidden
    reactions: list[ReactionOut]
