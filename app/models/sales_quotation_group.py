from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey
from app.db.base import TimestampMixin
from app.db.session import Base
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.sales_quotation_version import SalesQuotationVersion
    from app.models.sales_quotation_items import SalesQuotationItems


class SalesQuotationGroup(Base, TimestampMixin):
    __tablename__ = "sales_quotation_groups"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    version_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_quotation_versions.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)

    version: Mapped[Optional["SalesQuotationVersion"]] = relationship("SalesQuotationVersion", foreign_keys=[version_id], back_populates="groups")
    items: Mapped[list["SalesQuotationItems"]] = relationship("SalesQuotationItems", back_populates="group", cascade="all, delete-orphan")
