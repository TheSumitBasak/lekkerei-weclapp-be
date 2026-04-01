from sqlalchemy.orm import Session
from app.models.sales_channel import SalesChannel

def get_sales_channel_by_weclapp_key(db: Session, weclapp_key: str) -> SalesChannel:
    return db.query(SalesChannel).filter(SalesChannel.weclapp_key == weclapp_key).first()

def get_sales_channel_by_id(db:Session, id:int) -> SalesChannel:
    return db.query(SalesChannel).filter(SalesChannel.id == id).first()

def get_all_sales_channels(db:Session) -> list[SalesChannel]:
    return db.query(SalesChannel).all()

def create_sales_channel(db:Session, sales_channel:SalesChannel) -> SalesChannel:
    db.add(sales_channel)
    db.commit()
    db.refresh(sales_channel)
    return sales_channel

def update_sales_channel(db:Session, sales_channel:SalesChannel) -> SalesChannel:
    db.commit()
    db.refresh(sales_channel)
    return sales_channel

def delete_sales_channel(db:Session, sales_channel:SalesChannel) -> SalesChannel:
    db.delete(sales_channel)
    db.commit()
    return sales_channel