from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.number_range import NumberRange
from app.utils.query_fields import fields_to_load_only


def get_number_range_by_id(db: Session, id: int) -> NumberRange:
    return db.execute(select(NumberRange).where(NumberRange.id == id)).scalar_one_or_none()


def get_all_number_ranges(db: Session, fields: Optional[list[str]] = None) -> list[NumberRange]:
    stmt = select(NumberRange)
    if fields:
        opt = fields_to_load_only(NumberRange, fields)
        if opt:
            stmt = stmt.options(opt)
    else:
        stmt = stmt.options(
            load_only(
                NumberRange.id, NumberRange.name, NumberRange.prefix,
                NumberRange.start_date, NumberRange.end_date,
                NumberRange.start_number, NumberRange.current_number,
            )
        )
    return db.execute(stmt).scalars().all()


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
