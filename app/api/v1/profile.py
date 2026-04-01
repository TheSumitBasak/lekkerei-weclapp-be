from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserDataResponse, UserResponse
from app.schemas.base import ResponseBase
from app.api.dependencies import get_current_user
from app.crud.user import get_user_by_email, update_user
from pydantic import BaseModel, EmailStr
from typing import Optional

profile_router = APIRouter()


class ProfileUpdateRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: Optional[str] = None


@profile_router.get("/", response_model=UserDataResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return UserDataResponse(message="Profile fetched successfully", data=current_user)


@profile_router.put("/", response_model=UserDataResponse)
def update_profile(
    data: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.email != current_user.email:
        existing = get_user_by_email(db, data.email)
        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")

    current_user.first_name = data.first_name
    current_user.last_name = data.last_name
    current_user.email = data.email

    if data.password is not None:
        current_user.password = data.password

    user = update_user(db, current_user)
    return UserDataResponse(message="Profile updated successfully", data=user)
