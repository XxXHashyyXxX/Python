from datetime import datetime

from pydantic import BaseModel


class UserPublic(BaseModel):
    id: int
    username: str


class UserOut(UserPublic):
    created_at: datetime
