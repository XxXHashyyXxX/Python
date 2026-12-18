from typing import Literal

from pydantic import BaseModel

BlockStatus = Literal["blocked", "shadow_blocked"]


class FriendRequestCreate(BaseModel):
    username: str


class FriendRequestResult(BaseModel):
    id: int
    username: str
    status: Literal["pending", "accepted"]


class FriendOut(BaseModel):
    id: int
    username: str
    shadow_blocked: bool  # only ever true from your own point of view


class PendingRequest(BaseModel):
    id: int
    username: str
    hidden: bool = False  # from someone you blocked; only listed with include_hidden


class FriendRequestsOut(BaseModel):
    incoming: list[PendingRequest]
    outgoing: list[PendingRequest]


class BlockRequest(BaseModel):
    status: BlockStatus = "blocked"


class BlockOut(BaseModel):
    id: int
    username: str
    status: BlockStatus
