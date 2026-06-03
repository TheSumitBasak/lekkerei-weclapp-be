from app.core.enum import Pickup
from sqlalchemy import Enum
from sqlalchemy import JSON
from sqlalchemy import Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Text
from sqlalchemy import Date
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import Column
from sqlalchemy import Integer
from app.db.base import TimestampMixin
from app.db.session import Base
class SalesQuotationVersion(Base, TimestampMixin):
    __tablename__ = "sales_quotation_versions"

    id = Column(Integer, autoincrement=True, primary_key=True)
    version_number = Column(Integer, nullable=False)

    is_latest_version = Column(Boolean, default=True)
    is_published = Column(Boolean, default=False)

    quotation_id = Column(Integer, ForeignKey("sales_quotations.id", ondelete="CASCADE"))
    sales_channel_id = Column(Integer, ForeignKey("sales_channels.id"))
    date_of_delivery = Column(Date, nullable=False)
    guests = Column(Integer, nullable=False)
    po_number = Column(String(20))
    event_id = Column(Integer, ForeignKey("events.id"))
    time_of_delivery = Column(String(10), nullable=False)
    stand_by_time = Column(String(10), nullable=False)
    quotation_date = Column(Date, nullable=False)
    
    url1 = Column(Text)
    url2 = Column(Text)
    url3 = Column(Text)
    url4 = Column(Text)

    introductory_text = Column(Text)

    name = Column(String(50))
    email = Column(String(100))

    customer_note = Column(Text, nullable=True)

    has_new_customer_note = Column(Boolean, default=False)  # drives the badge in list view
    published_snapshot = Column(JSON, nullable=True)

    pickup = Column(Enum(Pickup), nullable=True)
    pickup_date = Column(Date, nullable=True)
    pickup_time = Column(String(10), nullable=True)

    address_id = Column(Integer, ForeignKey("addresses.id"), nullable=True)
    is_billing = Column(Boolean, default=False)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=True)
    
    event = relationship("Event", foreign_keys=[event_id])
    sales_channel = relationship("SalesChannel", foreign_keys=[sales_channel_id])
    quotation = relationship("SalesQuotation", foreign_keys=[quotation_id], back_populates="versions")
    groups = relationship("SalesQuotationGroup", back_populates="version", cascade="all, delete-orphan")
    address = relationship("Address", foreign_keys=[address_id])
    contact = relationship("Contact", foreign_keys=[contact_id])