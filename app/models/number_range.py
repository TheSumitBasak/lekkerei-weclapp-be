from app.core.enum import NumberRangeType
from sqlalchemy import Enum, Integer, String, Date
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
from datetime import date
from typing import Optional


class NumberRange(Base):
    __tablename__ = "number_ranges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[Optional[NumberRangeType]] = mapped_column(Enum(NumberRangeType), index=True)
    prefix: Mapped[Optional[str]] = mapped_column(String(50))
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    start_number: Mapped[Optional[str]] = mapped_column(String(50))
    current_number: Mapped[Optional[str]] = mapped_column(String(50))
