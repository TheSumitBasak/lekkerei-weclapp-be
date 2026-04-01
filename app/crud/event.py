from sqlalchemy.orm import Session
from app.models.events import Event
from app.schemas.event import EventCreate

def create_event(db:Session, event:EventCreate) -> Event:
    db.add(event)
    db.commit()
    db.refresh(event)
    return event

def get_event_by_id(db:Session, id:int) -> Event:
    return db.query(Event).filter(Event.id == id).first()

def get_all_events(db:Session) -> list[Event]:
    return db.query(Event).all()

def update_event(db:Session, event:Event) -> Event:
    db.commit()
    db.refresh(event)
    return event

def delete_event(db:Session, event:Event) -> Event:
    db.delete(event)
    db.commit()
    return event