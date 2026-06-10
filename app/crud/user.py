from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.user import User
from app.utils.query_fields import fields_to_load_only


def get_all_users(db: Session, fields: Optional[list[str]] = None) -> list[User]:
    stmt = select(User)
    if fields:
        opt = fields_to_load_only(User, fields)
        if opt:
            stmt = stmt.options(opt)
        if "accesses" in fields:
            stmt = stmt.options(selectinload(User.accesses))
    else:
        stmt = stmt.options(
            load_only(User.id, User.first_name, User.last_name, User.email),
            selectinload(User.accesses),
        )
    return db.execute(stmt).scalars().all()


def get_user_by_id(db: Session, id: int) -> User:
    return db.execute(
        select(User)
        .options(selectinload(User.accesses))
        .where(User.id == id)
    ).scalar_one_or_none()


def get_user_by_email(db: Session, email: str) -> User:
    # intentionally loads all columns (password needed for authentication)
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()


def create_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user: User) -> User:
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User) -> User:
    db.delete(user)
    db.commit()
    return user


def authenticate(db: Session, data) -> User | None:
    user = get_user_by_email(db, data.email)
    if not user or not user.compare_password(data.password):
        return None
    return user
