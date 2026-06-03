from app.schemas.base import ResponseBase
from pydantic import BaseModel
from datetime import date

class NumberRangeBase(BaseModel):
    name: str
    prefix: str
    start_date: date
    end_date: date
    start_number: str

class NumberRangeCreate(NumberRangeBase):
    pass

class NumberRangeUpdate(NumberRangeBase):
    pass

class NumberRange(NumberRangeBase):
    id: int
    current_number: str

    class Config:
        from_attributes = True

NumberRangeResponse = ResponseBase[NumberRange]
NumberRangeListResponse = ResponseBase[list[NumberRange]]