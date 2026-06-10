from sqlalchemy import Text, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from app.db.base import TimestampMixin
from typing import Optional


class Event(Base, TimestampMixin):
    __tablename__ = 'events'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[Optional[str]] = mapped_column(String(50))
    url1: Mapped[Optional[str]] = mapped_column(Text)
    url2: Mapped[Optional[str]] = mapped_column(Text)
    url3: Mapped[Optional[str]] = mapped_column(Text)
    url4: Mapped[Optional[str]] = mapped_column(Text)
