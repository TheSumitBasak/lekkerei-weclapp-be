from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.tax import Tax
from app.utils.query_fields import fields_to_load_only


def get_tax_by_weclapp_id(db: Session, weclapp_id: int) -> Tax:
    return db.execute(select(Tax).where(Tax.weclapp_id == weclapp_id)).scalar_one_or_none()


def get_tax_by_id(db: Session, id: int) -> Tax:
    return db.execute(select(Tax).where(Tax.id == id)).scalar_one_or_none()


def get_all_taxes(db: Session, fields: Optional[list[str]] = None) -> list[Tax]:
    stmt = select(Tax)
    if fields:
        opt = fields_to_load_only(Tax, fields)
        if opt:
            stmt = stmt.options(opt)
    else:
        stmt = stmt.options(load_only(Tax.id, Tax.name, Tax.percentage))
    return db.execute(stmt).scalars().all()


def create_tax(db: Session, tax: Tax) -> Tax:
    db.add(tax)
    db.commit()
    db.refresh(tax)
    return tax


def update_tax(db: Session, tax: Tax) -> Tax:
    db.commit()
    db.refresh(tax)
    return tax


def delete_tax(db: Session, tax: Tax) -> Tax:
    db.delete(tax)
    db.commit()
    return tax
