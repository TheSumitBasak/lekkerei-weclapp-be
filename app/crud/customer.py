from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.customer import Customer
from app.utils.query_fields import fields_to_load_only


def get_customer_by_id(db: Session, id: int) -> Customer:
    return db.execute(
        select(Customer)
        .options(
            selectinload(Customer.contacts),
            selectinload(Customer.addresses),
        )
        .where(Customer.id == id)
    ).scalar_one_or_none()


def get_customer_by_weclapp_id(db: Session, weclapp_id: int) -> Customer:
    return db.execute(select(Customer).where(Customer.weclapp_id == weclapp_id)).scalar_one_or_none()


def get_all_customers(db: Session, fields: Optional[list[str]] = None) -> list[Customer]:
    stmt = select(Customer)
    if fields:
        opt = fields_to_load_only(Customer, fields)
        if opt:
            stmt = stmt.options(opt)
        if "contacts" in fields:
            stmt = stmt.options(selectinload(Customer.contacts))
        if "addresses" in fields:
            stmt = stmt.options(selectinload(Customer.addresses))
    else:
        stmt = stmt.options(
            load_only(
                Customer.id,
                Customer.company,
                Customer.email,
                Customer.website,
                Customer.internal_note,
                Customer.sales_channel_id,
            ),
            selectinload(Customer.contacts),
            selectinload(Customer.addresses),
        )
    return db.execute(stmt).scalars().all()


def create_customer(db: Session, customer: Customer) -> Customer:
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def update_customer(db: Session, customer: Customer) -> Customer:
    db.commit()
    db.refresh(customer)
    return customer


def delete_customer(db: Session, customer: Customer) -> Customer:
    db.delete(customer)
    db.commit()
    return customer
