from sqlalchemy import Text
from app.db.session import Base
from sqlalchemy import Column, Integer, String, Float
from app.db.base_class import TimestampMixin

class Tax(Base, TimestampMixin):
    __tablename__ = "taxes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    weclapp_id = Column(Integer, unique=True, nullable=True)

    name=Column(Text)
    percentage = Column(Float)

    