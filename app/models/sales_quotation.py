from sqlalchemy import Boolean, Enum
from sqlalchemy import DateTime
from app.core.enum import QuotationStatus
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base import TimestampMixin
from app.db.session import Base
from app.utils.generator import generate_password

class SalesQuotation(Base, TimestampMixin):
    __tablename__ = "sales_quotations"

    id = Column(Integer, autoincrement=True, primary_key=True)
    sq_number = Column(String(20), unique=True, nullable=False)

    customer_id = Column(Integer, ForeignKey("customers.id"))
    password = Column(String(5), default=generate_password)

    # TODO: on accept create sales_order
    is_accepted = Column(Boolean, default=False)
    status = Column(Enum(QuotationStatus, name="quotation_status_enum"), default="DRAFT")
    last_note_at = Column(DateTime, nullable=True)

    created_by_id = Column(Integer, ForeignKey("users.id"))

    customer = relationship("Customer", foreign_keys=[customer_id])
    versions = relationship("SalesQuotationVersion", back_populates="quotation", cascade="all, delete-orphan")
    created_by = relationship("User", foreign_keys=[created_by_id])