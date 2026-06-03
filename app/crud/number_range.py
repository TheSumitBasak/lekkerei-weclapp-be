from typing import Optional
from sqlalchemy.orm import Session, load_only
from app.models.number_range import NumberRange
from app.utils.query_fields import fields_to_load_only


def get_number_range_by_weclapp_id(db: Session, weclapp_id: int) -> NumberRange:
    return db.query(NumberRange).filter(NumberRange.weclapp_id == weclapp_id).first()


def get_number_range_by_id(db: Session, id: int) -> NumberRange:
    return db.query(NumberRange).filter(NumberRange.id == id).first()


def get_all_number_ranges(db: Session, fields: Optional[list[str]] = None) -> list[NumberRange]:
    """
    fields: optional list of NumberRange column names to load.
            Defaults to loading only what NumberRange response schema needs.
    """
    query = db.query(NumberRange)
    if fields:
        opt = fields_to_load_only(NumberRange, fields)
        if opt:
            query = query.options(opt)
    else:
        query = query.options(load_only(NumberRange.id, NumberRange.name, NumberRange.prefix, NumberRange.start_date, NumberRange.end_date, NumberRange.start_number, NumberRange.current_number))
    return query.all()


def create_number_range(db: Session, number_range: NumberRange) -> NumberRange:
    db.add(number_range)
    db.commit()
    db.refresh(number_range)
    return number_range


def update_number_range(db: Session, number_range: NumberRange) -> NumberRange:
    db.commit()
    db.refresh(number_range)
    return number_range


def delete_number_range(db: Session, number_range: NumberRange) -> NumberRange:
    db.delete(number_range)
    db.commit()
    return number_range
