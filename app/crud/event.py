from typing import Optional
from sqlalchemy.orm import Session, load_only
from app.models.events import Event
from app.utils.query_fields import fields_to_load_only


def create_event(db: Session, event: Event) -> Event:
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def get_event_by_id(db: Session, id: int) -> Event:
    return db.query(Event).filter(Event.id == id).first()


def get_all_events(db: Session, fields: Optional[list[str]] = None) -> list[Event]:
    """
    fields: optional list of Event column names to load.
            Defaults to loading only what Event response schema needs.
    """
    query = db.query(Event)
    if fields:
        opt = fields_to_load_only(Event, fields)
        if opt:
            query = query.options(opt)
    else:
        query = query.options(
            load_only(Event.id, Event.name, Event.url1, Event.url2, Event.url3, Event.url4)
        )
    return query.all()


def update_event(db: Session, event: Event) -> Event:
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event: Event) -> Event:
    db.delete(event)
    db.commit()
    return event
