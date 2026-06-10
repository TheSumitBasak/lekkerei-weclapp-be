from app.db.session import Base
from sqlalchemy import Integer, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.article_production_steps import ArticleProductionStep

class ArticleProductionItems(Base, TimestampMixin):
    __tablename__ = "article_production_items"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)

    price: Mapped[float] = mapped_column(Float, nullable=False)
    production_step_id: Mapped[int] = mapped_column(Integer, ForeignKey("article_production_steps.id", ondelete="CASCADE"))

    production_step: Mapped[Optional["ArticleProductionStep"]] = relationship("ArticleProductionStep", back_populates="production_items")