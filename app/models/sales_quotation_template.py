from sqlalchemy import Text, Date, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from app.db.session import Base
from datetime import date
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.events import Event
    from app.models.sales_channel import SalesChannel
    from app.models.sales_quotation_group_template import SalesQuotationGroupTemplate


class SalesQuotationTemplate(Base, TimestampMixin):
    __tablename__ = "sales_quotation_templates"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    sqt_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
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
    email: Mapped[Optional[str]] = mapped_column(String(100))

    event: Mapped[Optional["Event"]] = relationship("Event", foreign_keys=[event_id])
    sales_channel: Mapped[Optional["SalesChannel"]] = relationship("SalesChannel", foreign_keys=[sales_channel_id])
    groups: Mapped[list["SalesQuotationGroupTemplate"]] = relationship("SalesQuotationGroupTemplate", back_populates="sales_quotation_template", cascade="all, delete-orphan")
