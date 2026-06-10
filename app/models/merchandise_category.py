from app.db.base import TimestampMixin
from app.db.session import Base
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from typing import Optional


class MerchandiseCategory(Base, TimestampMixin):
    __tablename__ = "merchandise_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category_number: Mapped[str] = mapped_column(String(10), nullable=False)
