from datetime import datetime

from pydantic import BaseModel, Field

ChatName = Field(min_length=1, max_length=100)


class ChatCreate(BaseModel):
    name: str = ChatName
    member_ids: list[int] = []


class ChatRename(BaseModel):
    name: str = ChatName


class MemberAdd(BaseModel):
    user_id: int


class ChatSummary(BaseModel):
    id: int
    name: str
    member_count: int
    unread_count: int
    last_message_at: datetime | None


class MemberOut(BaseModel):
    user_id: int
    username: str
    added_by: int
    added_at: datetime


class ChatDetail(BaseModel):
    id: int
    name: str
    members: list[MemberOut]
