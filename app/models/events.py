from sqlalchemy import Text
from app.db.session import Base
from sqlalchemy import Column, Integer, String
from app.db.base_class import TimestampMixin

class Event(Base, TimestampMixin):
    __tablename__ = 'events'

    id=Column(Integer, primary_key=True, autoincrement=True)
    name=Column(String(50))
    url1=Column(Text)
    url2=Column(Text)
    url3=Column(Text)
    url4=Column(Text)