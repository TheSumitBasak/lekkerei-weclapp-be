from sqlalchemy import Table, Column, Integer, ForeignKey
from app.db.session import Base

user_access = Table(
    "user_access",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
    Column("access_id", Integer, ForeignKey("accesses.id"), primary_key=True)
)

customer_contact = Table(
    "customer_contact",
    Base.metadata,
    Column("customer_id", Integer, ForeignKey("customers.id"), primary_key=True),
    Column("contact_id", Integer, ForeignKey("contacts.id"), primary_key=True)
)

customer_address = Table(
    "customer_address",
    Base.metadata,
    Column("customer_id", Integer, ForeignKey("customers.id"), primary_key=True),
    Column("address_id", Integer, ForeignKey("addresses.id"), primary_key=True)
)