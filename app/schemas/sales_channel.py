from app.schemas.base import ResponseBase
from pydantic import BaseModel

class SalesChannelBase(BaseModel):
    name: str
    is_bookmarked: bool

class SalesChannelCreate(SalesChannelBase):
    pass

class SalesChannelUpdate(SalesChannelBase):
    pass

class SalesChannel(SalesChannelBase):
    id: int

    class Config:
        from_attributes = True

SalesChannelResponse = ResponseBase[SalesChannel]
SalesChannelListResponse = ResponseBase[list[SalesChannel]]