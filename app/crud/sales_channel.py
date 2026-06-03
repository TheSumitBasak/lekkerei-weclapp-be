from typing import Optional
from sqlalchemy.orm import Session, load_only
from app.models.sales_channel import SalesChannel
from app.utils.query_fields import fields_to_load_only


def get_sales_channel_by_weclapp_key(db: Session, weclapp_key: str) -> SalesChannel:
    return db.query(SalesChannel).filter(SalesChannel.weclapp_key == weclapp_key).first()


def get_sales_channel_by_id(db: Session, id: int) -> SalesChannel:
    return db.query(SalesChannel).filter(SalesChannel.id == id).first()


def get_all_sales_channels(db: Session, fields: Optional[list[str]] = None) -> list[SalesChannel]:
    """
    fields: optional list of SalesChannel column names to load.
            Defaults to loading only what SalesChannel response schema needs.
    """
    query = db.query(SalesChannel)
    if fields:
        opt = fields_to_load_only(SalesChannel, fields)
        if opt:
            query = query.options(opt)
    else:
        query = query.options(
            load_only(SalesChannel.id, SalesChannel.name, SalesChannel.is_bookmarked)
        )
    return query.all()


def create_sales_channel(db: Session, sales_channel: SalesChannel) -> SalesChannel:
    db.add(sales_channel)
    db.commit()
    db.refresh(sales_channel)
    return sales_channel


def update_sales_channel(db: Session, sales_channel: SalesChannel) -> SalesChannel:
    db.commit()
    db.refresh(sales_channel)
    return sales_channel


def delete_sales_channel(db: Session, sales_channel: SalesChannel) -> SalesChannel:
    db.delete(sales_channel)
    db.commit()
    return sales_channel
