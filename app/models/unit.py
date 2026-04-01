from app.db.session import Base
from sqlalchemy import Column, Integer, String, Text
from app.db.base_class import TimestampMixin

class Unit(Base, TimestampMixin):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, autoincrement=True)
    weclapp_id = Column(Integer, unique=True, nullable=True)

    unit = Column(String(50))
    description_de = Column(Text)
    description_en = Column(Text)
    