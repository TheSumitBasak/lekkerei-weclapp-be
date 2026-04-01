from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy.schema import Column
from app.db.session import Base
from app.db.base_class import TimestampMixin

class Contact(Base, TimestampMixin):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    sequence = Column(Integer, nullable=False)
    
    primary_first_name = Column(String(50), nullable=True)
    primary_last_name = Column(String(50), nullable=True)
    primary_email = Column(String(100), nullable=True)
    primary_phone = Column(String(30), nullable=True)
    
    billing_first_name = Column(String(50), nullable=True)
    billing_last_name = Column(String(50), nullable=True)
    billing_email = Column(String(100), nullable=True)
    billing_phone = Column(String(30), nullable=True)

    customer = relationship("Customer", foreign_keys=[customer_id])
