from sqlalchemy.orm import Session
from app.models.tax import Tax

def get_tax_by_weclapp_id(db: Session, weclapp_id: int) -> Tax:
    return db.query(Tax).filter(Tax.weclapp_id == weclapp_id).first()

def get_tax_by_id(db:Session, id:int) -> Tax:
    return db.query(Tax).filter(Tax.id == id).first()

def get_all_taxes(db:Session) -> list[Tax]:
    return db.query(Tax).all()

def create_tax(db:Session, tax:Tax) -> Tax:
    db.add(tax)
    db.commit()
    db.refresh(tax)
    return tax

def update_tax(db:Session, tax:Tax) -> Tax:
    db.commit()
    db.refresh(tax)
    return tax

def delete_tax(db:Session, tax:Tax) -> Tax:
    db.delete(tax)
    db.commit()
    return tax