from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.address import Address
from app.models.relationship import customer_address


def get_address_by_id(db: Session, id: int) -> Address:
    return db.query(Address).filter(Address.id == id).first()


def get_all_addresses(db: Session) -> list[Address]:
    return (
        db.query(Address)
        .options(
            load_only(
                Address.id,
                Address.sequence,
                Address.billing_street,
                Address.billing_zip_code,
                Address.billing_city,
                Address.billing_country,
                Address.billing_email,
                Address.shipping_street,
                Address.shipping_zip_code,
                Address.shipping_city,
                Address.shipping_country,
            )
        )
        .all()
    )


def create_address(db: Session, address: Address) -> Address:
    db.add(address)
    db.commit()
    db.refresh(address)
    return address


def update_address(db: Session, address: Address) -> Address:
    db.commit()
    db.refresh(address)
    return address


def delete_address(db: Session, address: Address) -> Address:
    db.delete(address)
    db.commit()
    return address


def delete_addresses_for_customer(db: Session, customer_id: int) -> None:
    address_ids = [
        row[0]
        for row in db.execute(
            select(customer_address.c.address_id).where(
                customer_address.c.customer_id == customer_id
            )
        ).fetchall()
    ]
    db.execute(
        customer_address.delete().where(customer_address.c.customer_id == customer_id)
    )
    for aid in address_ids:
        address = db.query(Address).filter(Address.id == aid).first()
        if address:
            db.delete(address)
