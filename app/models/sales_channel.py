from app.db.session import Base
from sqlalchemy import Column, Integer, String, Boolean
from app.db.base_class import TimestampMixin

class SalesChannel(Base, TimestampMixin):
    __tablename__ = "sales_channels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    weclapp_id = Column(Integer, unique=True, nullable=True)
    weclapp_key = Column(String(50), unique=True, nullable=True)

    name = Column(String(50))
    is_bookmarked = Column(Boolean, default=False)
