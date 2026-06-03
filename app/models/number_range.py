from app.core.enum import NumberRangeType
from sqlalchemy import Enum
from sqlalchemy import Column, Integer
from sqlalchemy import String, Date
from app.db.session import Base

class NumberRange(Base):
    __tablename__ = "number_ranges"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(Enum(NumberRangeType), index=True)
    prefix = Column(String(50))
    start_date = Column(Date)
    end_date = Column(Date)
    start_number = Column(String(50))
    current_number = Column(String(50))