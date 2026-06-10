from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.access import Access


def get_access_by_id(db: Session, id: int) -> Access:
    return db.execute(select(Access).where(Access.id == id)).scalar_one_or_none()


def get_all_accesses(db: Session) -> list[Access]:
    return db.execute(select(Access)).scalars().all()


def create_access(db: Session, access: Access) -> Access:
    db.add(access)
    db.commit()
    db.refresh(access)
    return access


def update_access(db: Session, access: Access) -> Access:
    db.commit()
    db.refresh(access)
    return access


def delete_access(db: Session, access: Access) -> Access:
    db.delete(access)
    db.commit()
    return access
