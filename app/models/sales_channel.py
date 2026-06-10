from app.db.session import Base
from sqlalchemy import Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import TimestampMixin
from typing import Optional


class SalesChannel(Base, TimestampMixin):
    __tablename__ = "sales_channels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    weclapp_key: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    name: Mapped[Optional[str]] = mapped_column(String(50))
    is_bookmarked: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
