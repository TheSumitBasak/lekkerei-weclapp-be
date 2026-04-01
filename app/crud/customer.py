from sqlalchemy.orm import Session
from app.models.customer import Customer


def get_customer_by_id(db: Session, id: int) -> Customer:
    return db.query(Customer).filter(Customer.id == id).first()


def get_customer_by_weclapp_id(db: Session, weclapp_id: int) -> Customer:
    return db.query(Customer).filter(Customer.weclapp_id == weclapp_id).first()


def get_all_customers(db: Session) -> list[Customer]:
    return db.query(Customer).all()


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
