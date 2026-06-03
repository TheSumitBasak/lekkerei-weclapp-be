from sqlalchemy import Text
from sqlalchemy import Enum
from sqlalchemy import Date
from sqlalchemy import Boolean
from sqlalchemy import JSON
from app.core.enum import QuotationStatus
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base import TimestampMixin
from app.db.session import Base

class SalesQuotationTemplate(Base, TimestampMixin):
    __tablename__ = "sales_quotation_templates"

    id = Column(Integer, autoincrement=True, primary_key=True)
    sqt_number = Column(String(20), unique=True, nullable=False)

    name = Column(String(255), nullable=False)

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

    event = relationship("Event", foreign_keys=[event_id])
    sales_channel = relationship("SalesChannel", foreign_keys=[sales_channel_id])
    groups = relationship("SalesQuotationGroupTemplate", back_populates="sales_quotation_template", cascade="all, delete-orphan")