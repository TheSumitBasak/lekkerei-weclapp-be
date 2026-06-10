from sqlalchemy import select
from sqlalchemy.orm import Session, load_only
from app.models.contact import Contact
from app.models.relationship import customer_contact


def get_contact_by_id(db: Session, id: int) -> Contact:
    return db.execute(select(Contact).where(Contact.id == id)).scalar_one_or_none()


def get_all_contacts(db: Session) -> list[Contact]:
    return db.execute(
        select(Contact).options(
            load_only(
                Contact.id,
                Contact.sequence,
                Contact.primary_first_name,
                Contact.primary_last_name,
                Contact.primary_email,
                Contact.primary_phone,
                Contact.billing_first_name,
                Contact.billing_last_name,
                Contact.billing_email,
                Contact.billing_phone,
            )
        )
    ).scalars().all()


def create_contact(db: Session, contact: Contact) -> Contact:
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def update_contact(db: Session, contact: Contact) -> Contact:
    db.commit()
    db.refresh(contact)
    return contact


def delete_contact(db: Session, contact: Contact) -> Contact:
    db.delete(contact)
    db.commit()
    return contact


def delete_contacts_for_customer(db: Session, customer_id: int) -> None:
    contact_ids = db.execute(
        select(customer_contact.c.contact_id).where(
            customer_contact.c.customer_id == customer_id
        )
    ).scalars().all()
    db.execute(
        customer_contact.delete().where(customer_contact.c.customer_id == customer_id)
    )
    for cid in contact_ids:
        contact = db.execute(select(Contact).where(Contact.id == cid)).scalar_one_or_none()
        if contact:
            db.delete(contact)
