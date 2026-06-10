from app.core.enum import Pickup
from sqlalchemy import Enum, JSON, Boolean, Text, Date, ForeignKey, String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from app.db.session import Base
from datetime import date
from typing import Optional, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.events import Event
    from app.models.sales_channel import SalesChannel
    from app.models.sales_quotation import SalesQuotation
    from app.models.sales_quotation_group import SalesQuotationGroup
    from app.models.address import Address
    from app.models.contact import Contact


class SalesQuotationVersion(Base, TimestampMixin):
    __tablename__ = "sales_quotation_versions"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_latest_version: Mapped[Optional[bool]] = mapped_column(Boolean, default=True)
    is_published: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    quotation_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_quotations.id", ondelete="CASCADE"))
    sales_channel_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_channels.id"))
    date_of_delivery: Mapped[date] = mapped_column(Date, nullable=False)
    guests: Mapped[int] = mapped_column(Integer, nullable=False)
    po_number: Mapped[Optional[str]] = mapped_column(String(20))
    event_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("events.id"))
    time_of_delivery: Mapped[str] = mapped_column(String(10), nullable=False)
    stand_by_time: Mapped[str] = mapped_column(String(10), nullable=False)
    quotation_date: Mapped[date] = mapped_column(Date, nullable=False)

    url1: Mapped[Optional[str]] = mapped_column(Text)
    url2: Mapped[Optional[str]] = mapped_column(Text)
    url3: Mapped[Optional[str]] = mapped_column(Text)
    url4: Mapped[Optional[str]] = mapped_column(Text)

    introductory_text: Mapped[Optional[str]] = mapped_column(Text)
    name: Mapped[Optional[str]] = mapped_column(String(50))
    email: Mapped[Optional[str]] = mapped_column(String(100))
    customer_note: Mapped[Optional[str]] = mapped_column(Text)

    has_new_customer_note: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)  # drives the badge in list view
    published_snapshot: Mapped[Optional[Any]] = mapped_column(JSON)

    pickup: Mapped[Optional[Pickup]] = mapped_column(Enum(Pickup))
    pickup_date: Mapped[Optional[date]] = mapped_column(Date)
    pickup_time: Mapped[Optional[str]] = mapped_column(String(10))

    address_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("addresses.id"))
    is_billing: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    contact_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("contacts.id"))

    event: Mapped[Optional["Event"]] = relationship("Event", foreign_keys=[event_id])
    sales_channel: Mapped[Optional["SalesChannel"]] = relationship("SalesChannel", foreign_keys=[sales_channel_id])
    quotation: Mapped[Optional["SalesQuotation"]] = relationship("SalesQuotation", foreign_keys=[quotation_id], back_populates="versions")
    groups: Mapped[list["SalesQuotationGroup"]] = relationship("SalesQuotationGroup", back_populates="version", cascade="all, delete-orphan")
    address: Mapped[Optional["Address"]] = relationship("Address", foreign_keys=[address_id])
    contact: Mapped[Optional["Contact"]] = relationship("Contact", foreign_keys=[contact_id])
