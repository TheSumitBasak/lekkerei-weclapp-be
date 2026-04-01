from app.schemas.base import ResponseBase
from pydantic import BaseModel
from typing import Optional


class Event(BaseModel):
    id: int
    name: str
    url1: Optional[str] = None
    url2: Optional[str] = None
    url3: Optional[str] = None
    url4: Optional[str] = None

    class Config:
        from_attributes = True


class EventCreate(BaseModel):
    name: str
    url1: Optional[str] = None
    url2: Optional[str] = None
    url3: Optional[str] = None
    url4: Optional[str] = None


class EventUpdate(BaseModel):
    name: Optional[str] = None
    url1: Optional[str] = None
    url2: Optional[str] = None
    url3: Optional[str] = None
    url4: Optional[str] = None


EventDataResponse = ResponseBase[Event]
EventListResponse = ResponseBase[list[Event]]
