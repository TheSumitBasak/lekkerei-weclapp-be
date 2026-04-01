from sqlalchemy.orm import Session
from app.models.unit import Unit

def get_unit_by_weclapp_id(db: Session, weclapp_id: int) -> Unit:
    return db.query(Unit).filter(Unit.weclapp_id == weclapp_id).first()

def get_unit_by_id(db:Session, id:int) -> Unit:
    return db.query(Unit).filter(Unit.id == id).first()

def get_all_units(db:Session) -> list[Unit]:
    return db.query(Unit).all()

def create_unit(db:Session, unit:Unit) -> Unit:
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit

def update_unit(db:Session, unit:Unit) -> Unit:
    db.commit()
    db.refresh(unit)
    return unit

def delete_unit(db:Session, unit:Unit) -> Unit:
    db.delete(unit)
    db.commit()
    return unit