from sqlalchemy import Boolean, Enum, DateTime, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.enum import QuotationStatus
from app.db.base import TimestampMixin
from app.db.session import Base
from app.utils.generator import generate_password
from datetime import datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.user import User
    from app.models.sales_quotation_version import SalesQuotationVersion


class SalesQuotation(Base, TimestampMixin):
    __tablename__ = "sales_quotations"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    sq_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    customer_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("customers.id"))
    password: Mapped[Optional[str]] = mapped_column(String(5), default=generate_password)
    # TODO: on accept create sales_order
    is_accepted: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    status: Mapped[Optional[QuotationStatus]] = mapped_column(Enum(QuotationStatus, name="quotation_status_enum"), default="DRAFT")
    last_note_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"))

    customer: Mapped[Optional["Customer"]] = relationship("Customer", foreign_keys=[customer_id])
    versions: Mapped[list["SalesQuotationVersion"]] = relationship("SalesQuotationVersion", back_populates="quotation", cascade="all, delete-orphan")
    created_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_id])
