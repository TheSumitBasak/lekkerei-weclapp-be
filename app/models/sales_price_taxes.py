from app.db.session import Base
from sqlalchemy import Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.tax import Tax
    from app.models.article import Article
    from app.models.sales_price_tax_items import SalesPriceTaxItems


class SalesPriceTaxes(Base, TimestampMixin):
    __tablename__ = "sales_price_taxes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tax_id: Mapped[int] = mapped_column(Integer, ForeignKey("taxes.id"), nullable=False)

    article_id: Mapped[int] = mapped_column(Integer, ForeignKey("articles.id"))

    tax: Mapped[Optional["Tax"]] = relationship("Tax")
    tax_items: Mapped[Optional["SalesPriceTaxItems"]] = relationship("SalesPriceTaxItems", back_populates="sales_tax")
    article: Mapped[Optional["Article"]] = relationship("Article", back_populates="sales_price_taxes")
