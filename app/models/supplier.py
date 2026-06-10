from sqlalchemy import Boolean, Enum, DateTime, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.enum import QuotationStatus
from app.db.base import TimestampMixin
from app.db.session import Base
from datetime import datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user import User

class Supplier(Base, TimestampMixin):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    supplier_number: Mapped[str] = mapped_column(String(50), unique=True)

    company: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    
    contact_first_name: Mapped[Optional[str]] = mapped_column(String(50))
    contact_last_name: Mapped[Optional[str]] = mapped_column(String(50))
    contact_email: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), unique=True)

    billing_first_name: Mapped[Optional[str]] = mapped_column(String(50))
    billing_last_name: Mapped[Optional[str]] = mapped_column(String(50))
    billing_email: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    billing_phone: Mapped[Optional[str]] = mapped_column(String(20), unique=True)

    street: Mapped[Optional[str]] = mapped_column(String(100))
    postal_code: Mapped[Optional[str]] = mapped_column(String(20))
    city: Mapped[Optional[str]] = mapped_column(String(50))
    country: Mapped[Optional[str]] = mapped_column(String(50))

    responsible_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"))
    responsible_user: Mapped[Optional["User"]] = relationship("User", back_populates="suppliers")