from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.access import Access
from app.schemas.user import UserCreateRequest, UserUpdateRequest, UserDataResponse, UserListResponse, UserSummary, UserSummaryListResponse
from app.crud.user import (
    get_all_users,
    get_user_by_id,
    get_user_by_email,
    create_user,
    update_user,
    delete_user,
)
from app.api.dependencies import RequireAccess, get_current_user

user_router = APIRouter()


@user_router.get("/summary", response_model=UserSummaryListResponse)
def list_users_summary(
    search: Optional[str] = None,
    # current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if search:
        query = query.filter(
            or_(
                User.first_name.ilike(f"%{search}%"),
                User.last_name.ilike(f"%{search}%"),
            )
        )
    users = query.limit(4).all()
    return UserSummaryListResponse(
        message="Users fetched successfully",
        data=[UserSummary.from_orm_user(u) for u in users],
    )


@user_router.get("/", response_model=UserListResponse)
def list_users(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,first_name,email,accesses"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/users")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    users = get_all_users(db, fields=field_list)
    return UserListResponse(message="Users fetched successfully", data=users)


@user_router.get("/{id}", response_model=UserDataResponse)
def get_user(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/users")), db: Session = Depends(get_db)):
    user = get_user_by_id(db, id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserDataResponse(message="User fetched successfully", data=user)


@user_router.post("/", response_model=UserDataResponse)
def create(data: UserCreateRequest, current_user: User = Depends(RequireAccess("/dashboard/settings/users")), db: Session = Depends(get_db)):
    existing = get_user_by_email(db, data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    accesses = db.query(Access).filter(Access.id.in_(data.access_ids)).all()
    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        email=data.email,
        password=data.password,
    )
    user.accesses = accesses
    user = create_user(db, user)
    return UserDataResponse(message="User created successfully", data=user)


@user_router.put("/{id}", response_model=UserDataResponse)
def update(id: int, data: UserUpdateRequest, current_user: User = Depends(RequireAccess("/dashboard/settings/users")), db: Session = Depends(get_db)):
    user = get_user_by_id(db, id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.first_name = data.first_name
    user.last_name = data.last_name
    user.email = data.email

    if data.password is not None:
        user.password = data.password

    if data.access_ids is not None:
        accesses = db.query(Access).filter(Access.id.in_(data.access_ids)).all()
        user.accesses = accesses

    user = update_user(db, user)
    return UserDataResponse(message="User updated successfully", data=user)


@user_router.delete("/{id}", response_model=UserDataResponse)
def delete(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/users")), db: Session = Depends(get_db)):
    user = get_user_by_id(db, id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user = delete_user(db, user)
    return UserDataResponse(message="User deleted successfully", data=user)

