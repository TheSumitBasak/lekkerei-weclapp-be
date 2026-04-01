from app.db.session import Base
from sqlalchemy import Column, Integer, String, Text

class Access(Base):
    __tablename__ = 'accesses'

    id=Column(Integer, primary_key=True, autoincrement=True)
    name=Column(String(50))
    url=Column(Text)