from app.db.session import Base
from sqlalchemy import Integer, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING


if TYPE_CHECKING:
    from app.models.article_production_items import ArticleProductionItems
    from app.models.article import Article

class ArticleProductionStep(Base, TimestampMixin):
    __tablename__ = "article_production_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    article_id: Mapped[int] = mapped_column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), nullable=False)

    production_items: Mapped[list["ArticleProductionItems"]] = relationship("ArticleProductionItems", back_populates="production_step", cascade="all, delete-orphan")
    article: Mapped["Article"] = relationship("Article", back_populates="production_steps")