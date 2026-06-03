from typing import Optional
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.user import User
from app.utils.query_fields import fields_to_load_only


def get_all_users(db: Session, fields: Optional[list[str]] = None) -> list[User]:
    """
    fields: optional list of User column names to load (e.g. ["id", "email"]).
            Include "accesses" to load access relationships.
            Defaults to loading only what UserResponse schema needs (excludes password).
    """
    query = db.query(User)
    if fields:
        opt = fields_to_load_only(User, fields)
        if opt:
            query = query.options(opt)
        if "accesses" in fields:
            query = query.options(selectinload(User.accesses))
    else:
        query = query.options(
            load_only(
                User.id,
                User.first_name,
                User.last_name,
                User.email,
            ),
            selectinload(User.accesses),
        )
    return query.all()


def get_user_by_id(db: Session, id: int) -> User:
    return (
        db.query(User)
        .options(selectinload(User.accesses))
        .filter(User.id == id)
        .first()
    )


def get_user_by_email(db: Session, email: str) -> User:
    # intentionally loads all columns (password needed for authentication)
    return db.query(User).filter(User.email == email).first()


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
