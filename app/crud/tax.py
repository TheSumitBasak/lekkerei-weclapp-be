from typing import Optional
from sqlalchemy.orm import Session, load_only
from app.models.tax import Tax
from app.utils.query_fields import fields_to_load_only


def get_tax_by_weclapp_id(db: Session, weclapp_id: int) -> Tax:
    return db.query(Tax).filter(Tax.weclapp_id == weclapp_id).first()


def get_tax_by_id(db: Session, id: int) -> Tax:
    return db.query(Tax).filter(Tax.id == id).first()


def get_all_taxes(db: Session, fields: Optional[list[str]] = None) -> list[Tax]:
    """
    fields: optional list of Tax column names to load.
            Defaults to loading only what Tax response schema needs.
    """
    query = db.query(Tax)
    if fields:
        opt = fields_to_load_only(Tax, fields)
        if opt:
            query = query.options(opt)
    else:
        query = query.options(load_only(Tax.id, Tax.name, Tax.percentage))
    return query.all()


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
