from sqlalchemy.orm import relationship
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy.schema import Column
from app.db.base_class import TimestampMixin
from app.db.session import Base

class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    weclapp_id = Column(Integer, unique=True, nullable=False)

    company = Column(Text, nullable=False)
    email = Column(String(100), nullable=True)
    website = Column(Text, nullable=True)
    responsible_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))

    internal_note = Column(Text, nullable=True)
    sales_channel_id = Column(Integer, ForeignKey("sales_channels.id", ondelete="SET NULL"))

    addresses = relationship("Address", back_populates="customer")
    contacts = relationship("Contact", back_populates="customer")
    responsible = relationship("User", foreign_keys=[responsible_id])
