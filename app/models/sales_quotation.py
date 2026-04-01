from sqlalchemy import Enum
from sqlalchemy import DateTime
from app.core.enum import QuotationStatus
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base_class import TimestampMixin
from app.db.session import Base

class SalesQuotation(Base, TimestampMixin):
    __tablename__ = "sales_quotations"

    id = Column(Integer, autoincrement=True, primary_key=True)
    sq_number = Column(String(20), unique=True, nullable=False)

    customer_id = Column(Integer, ForeignKey("customers.id"))
    password = Column(String(5))

    # TODO: on accept create sales_order
    status = Column(Enum(QuotationStatus, name="quotation_status_enum"), default="DRAFT")
    last_note_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", foreign_keys=[customer_id])
    versions = relationship("SalesQuotationVersion", back_populates="quotation", cascade="all, delete-orphan")