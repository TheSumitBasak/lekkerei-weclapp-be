from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.sales_channel import SalesChannel
from app.utils.query_fields import fields_to_load_only


def get_sales_channel_by_weclapp_key(db: Session, weclapp_key: str) -> SalesChannel:
    return db.execute(select(SalesChannel).where(SalesChannel.weclapp_key == weclapp_key)).scalar_one_or_none()


def get_sales_channel_by_id(db: Session, id: int) -> SalesChannel:
    return db.execute(select(SalesChannel).where(SalesChannel.id == id)).scalar_one_or_none()


def get_all_sales_channels(db: Session, fields: Optional[list[str]] = None) -> list[SalesChannel]:
    stmt = select(SalesChannel)
    if fields:
        opt = fields_to_load_only(SalesChannel, fields)
        if opt:
            stmt = stmt.options(opt)
    else:
        stmt = stmt.options(
            load_only(SalesChannel.id, SalesChannel.name, SalesChannel.is_bookmarked)
        )
    return db.execute(stmt).scalars().all()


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
