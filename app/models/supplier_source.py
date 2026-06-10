from sqlalchemy import Boolean, Enum, DateTime, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.enum import QuotationStatus
from app.db.base import TimestampMixin
from app.db.session import Base
from datetime import datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.article import Article

class SupplierSource(Base, TimestampMixin):
    __tablename__ = "supplier_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(Integer, ForeignKey("suppliers.id"), nullable=False)
    
    article_number: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[float] = mapped_column(nullable=False)

    article_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("articles.id"), nullable=True)
    article: Mapped[Optional["Article"]] = relationship("Article", back_populates="supplier_sources")