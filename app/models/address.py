from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Text, String, ForeignKey, Integer
from app.db.session import Base
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.customer import Customer


class Address(Base, TimestampMixin):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("customers.id"))
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)

    billing_street: Mapped[Optional[str]] = mapped_column(Text)
    billing_zip_code: Mapped[Optional[str]] = mapped_column(String(30))
    billing_city: Mapped[Optional[str]] = mapped_column(Text)
    billing_country: Mapped[Optional[str]] = mapped_column(Text)
    billing_email: Mapped[Optional[str]] = mapped_column(String(100))

    shipping_street: Mapped[Optional[str]] = mapped_column(Text)
    shipping_zip_code: Mapped[Optional[str]] = mapped_column(String(30))
    shipping_city: Mapped[Optional[str]] = mapped_column(Text)
    shipping_country: Mapped[Optional[str]] = mapped_column(Text)

    customer: Mapped[Optional["Customer"]] = relationship("Customer", foreign_keys=[customer_id])
