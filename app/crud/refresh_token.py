import datetime
from datetime import timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.refresh_token import RefreshToken


def get_by_token(db: Session, token: str) -> RefreshToken:
    return db.execute(select(RefreshToken).where(RefreshToken.token == token)).scalar_one_or_none()


def _create(db: Session, refresh_token: RefreshToken) -> RefreshToken:
    db.add(refresh_token)
    db.commit()
    db.refresh(refresh_token)
    return refresh_token


def delete(db: Session, refresh_token: RefreshToken) -> RefreshToken:
    db.delete(refresh_token)
    db.commit()
    return refresh_token


def create_refresh_token(db: Session, user_id: int) -> RefreshToken:
    refresh_token = RefreshToken(user_id=user_id, expires_at=datetime.datetime.utcnow() + timedelta(days=7))
    return _create(db, refresh_token)
