from app.schemas.base import ResponseBase
from app.schemas.access import AccessInDB
from pydantic import BaseModel, EmailStr
from typing import Optional

class UserSummary(BaseModel):
    id: int
    name: str

    @classmethod
    def from_orm_user(cls, user) -> "UserSummary":
        return cls(id=user.id, name=f"{user.first_name} {user.last_name}".strip())

    class Config:
        from_attributes = True


UserSummaryListResponse = ResponseBase[list[UserSummary]]


class UserBase(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr

class UserCreateRequest(UserBase):
    password: str
    access_ids: list[int]

class UserUpdateRequest(UserBase):
    password: Optional[str] = None
    access_ids: Optional[list[int]] = None

class UserResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    accesses: list[AccessInDB] = []

    class Config:
        from_attributes = True

UserDataResponse = ResponseBase[UserResponse]
UserListResponse = ResponseBase[list[UserResponse]]