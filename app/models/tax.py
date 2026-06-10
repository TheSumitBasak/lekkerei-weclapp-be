from sqlalchemy import Text, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from app.db.base import TimestampMixin
from typing import Optional


class Tax(Base, TimestampMixin):
    __tablename__ = "taxes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    name: Mapped[Optional[str]] = mapped_column(Text)
    percentage: Mapped[Optional[float]] = mapped_column(Float)
