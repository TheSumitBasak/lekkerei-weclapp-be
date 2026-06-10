from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.events import Event
from app.utils.query_fields import fields_to_load_only


def create_event(db: Session, event: Event) -> Event:
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_event_by_id(db: Session, id: int) -> Event:
    return db.execute(select(Event).where(Event.id == id)).scalar_one_or_none()


def get_all_events(db: Session, fields: Optional[list[str]] = None) -> list[Event]:
    stmt = select(Event)
    if fields:
        opt = fields_to_load_only(Event, fields)
        if opt:
            stmt = stmt.options(opt)
    else:
        stmt = stmt.options(
            load_only(Event.id, Event.name, Event.url1, Event.url2, Event.url3, Event.url4)
        )
    return db.execute(stmt).scalars().all()


def update_event(db: Session, event: Event) -> Event:
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event: Event) -> Event:
    db.delete(event)
    db.commit()
    return event
