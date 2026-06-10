from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, Integer, String
from app.db.session import Base
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.customer import Customer


class Contact(Base, TimestampMixin):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("customers.id"))
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)

    primary_first_name: Mapped[Optional[str]] = mapped_column(String(50))
    primary_last_name: Mapped[Optional[str]] = mapped_column(String(50))
    primary_email: Mapped[Optional[str]] = mapped_column(String(100))
    primary_phone: Mapped[Optional[str]] = mapped_column(String(30))

    billing_first_name: Mapped[Optional[str]] = mapped_column(String(50))
    billing_last_name: Mapped[Optional[str]] = mapped_column(String(50))
    billing_email: Mapped[Optional[str]] = mapped_column(String(100))
    billing_phone: Mapped[Optional[str]] = mapped_column(String(30))

    customer: Mapped[Optional["Customer"]] = relationship("Customer", foreign_keys=[customer_id])
