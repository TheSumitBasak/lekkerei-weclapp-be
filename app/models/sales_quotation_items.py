from sqlalchemy import Boolean, Text, Float, ForeignKey, String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from app.db.session import Base
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.sales_quotation_group import SalesQuotationGroup
    from app.models.article import Article


class SalesQuotationItems(Base, TimestampMixin):
    __tablename__ = "sales_quotation_items"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    group_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_quotation_groups.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    nr: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Optional[float]] = mapped_column(Float, default=0)
    price: Mapped[Optional[float]] = mapped_column(Float, default=0)
    discount: Mapped[Optional[float]] = mapped_column(Float, default=0)
    tax: Mapped[Optional[float]] = mapped_column(Float, default=0)
    is_child: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    article_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("articles.id"))
    customer_note: Mapped[Optional[str]] = mapped_column(Text)

    group: Mapped[Optional["SalesQuotationGroup"]] = relationship("SalesQuotationGroup", foreign_keys=[group_id], back_populates="items")
    article: Mapped[Optional["Article"]] = relationship("Article", foreign_keys=[article_id])
