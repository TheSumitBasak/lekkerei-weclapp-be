from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Text, ForeignKey, Integer
from app.db.base import TimestampMixin
from app.db.session import Base
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.address import Address
    from app.models.contact import Contact
    from app.models.user import User


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    company: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100))
    website: Mapped[Optional[str]] = mapped_column(Text)
    responsible_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    internal_note: Mapped[Optional[str]] = mapped_column(Text)
    sales_channel_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_channels.id", ondelete="SET NULL"))

    addresses: Mapped[list["Address"]] = relationship("Address", back_populates="customer")
    contacts: Mapped[list["Contact"]] = relationship("Contact", back_populates="customer")
    responsible: Mapped[Optional["User"]] = relationship("User", foreign_keys=[responsible_id])
