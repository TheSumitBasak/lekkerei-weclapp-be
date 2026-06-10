from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.unit import Unit
from app.utils.query_fields import fields_to_load_only


def get_unit_by_weclapp_id(db: Session, weclapp_id: int) -> Unit:
    return db.execute(select(Unit).where(Unit.weclapp_id == weclapp_id)).scalar_one_or_none()


def get_unit_by_id(db: Session, id: int) -> Unit:
    return db.execute(select(Unit).where(Unit.id == id)).scalar_one_or_none()


def get_all_units(db: Session, fields: Optional[list[str]] = None) -> list[Unit]:
    stmt = select(Unit)
    if fields:
        opt = fields_to_load_only(Unit, fields)
        if opt:
            stmt = stmt.options(opt)
    else:
        stmt = stmt.options(
            load_only(Unit.id, Unit.unit, Unit.description_de, Unit.description_en)
        )
    return db.execute(stmt).scalars().all()


def create_unit(db: Session, unit: Unit) -> Unit:
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit


def update_unit(db: Session, unit: Unit) -> Unit:
    db.commit()
    db.refresh(unit)
    return unit


def delete_unit(db: Session, unit: Unit) -> Unit:
    db.delete(unit)
    db.commit()
    return unit
