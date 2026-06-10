from app.db.session import Base
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import TimestampMixin
from typing import Optional


class Unit(Base, TimestampMixin):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    description_de: Mapped[Optional[str]] = mapped_column(Text)
    description_en: Mapped[Optional[str]] = mapped_column(Text)
