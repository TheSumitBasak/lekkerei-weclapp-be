from typing import Optional
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.customer import Customer
from app.utils.query_fields import fields_to_load_only


def get_customer_by_id(db: Session, id: int) -> Customer:
    return (
        db.query(Customer)
        .options(
            selectinload(Customer.contacts),
            selectinload(Customer.addresses),
        )
        .filter(Customer.id == id)
        .first()
    )


def get_customer_by_weclapp_id(db: Session, weclapp_id: int) -> Customer:
    return db.query(Customer).filter(Customer.weclapp_id == weclapp_id).first()


def get_all_customers(db: Session, fields: Optional[list[str]] = None) -> list[Customer]:
    """
    fields: optional list of column names to load (e.g. ["id", "company"]).
            Pass "contacts" or "addresses" to include those relationships.
            Defaults to loading only what the Customer response schema needs.
    """
    query = db.query(Customer)
    if fields:
        opt = fields_to_load_only(Customer, fields)
        if opt:
            query = query.options(opt)
        if "contacts" in fields:
            query = query.options(selectinload(Customer.contacts))
        if "addresses" in fields:
            query = query.options(selectinload(Customer.addresses))
    else:
        query = query.options(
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
    return query.all()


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
