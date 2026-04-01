from sqlalchemy.orm import relationship
from sqlalchemy import Text, String
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy.schema import Column
from app.db.session import Base
from app.db.base_class import TimestampMixin

class Address(Base, TimestampMixin):
    __tablename__ = "addresses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    sequence = Column(Integer, nullable=False)
    
    billing_street = Column(Text, nullable=True)
    billing_zip_code = Column(String(10), nullable=True)
    billing_city = Column(Text, nullable=True)
    billing_country = Column(Text, nullable=True)
    billing_email = Column(String(100), nullable=True)
    
    shipping_street = Column(Text, nullable=True)
    shipping_zip_code = Column(String(10), nullable=True)
    shipping_city = Column(Text, nullable=True)
    shipping_country = Column(Text, nullable=True)

    customer = relationship("Customer", foreign_keys=[customer_id])