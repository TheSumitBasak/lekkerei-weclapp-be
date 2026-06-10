from app.db.session import Base
from sqlalchemy import Integer, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.article import Article


class SalesBillOfMaterialsItem(Base, TimestampMixin):
    __tablename__ = "sales_bill_of_materials_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_article_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))
    child_article_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))
    quantity: Mapped[Optional[float]] = mapped_column(Float)
    sequence: Mapped[Optional[int]] = mapped_column(Integer)

    parent_article: Mapped[Optional["Article"]] = relationship("Article", foreign_keys="[SalesBillOfMaterialsItem.parent_article_id]")
    child_article: Mapped[Optional["Article"]] = relationship("Article", foreign_keys="[SalesBillOfMaterialsItem.child_article_id]")
