from app.db.session import Base
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from typing import Optional


class Access(Base):
    __tablename__ = 'accesses'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[Optional[str]] = mapped_column(String(50))
    url: Mapped[Optional[str]] = mapped_column(Text)
