from app.schemas.base import ResponseBase
from pydantic import BaseModel

class TaxBase(BaseModel):
    name: str
    percentage: float

class TaxCreate(TaxBase):
    pass

class TaxUpdate(TaxBase):
    pass

class Tax(TaxBase):
    id: int

    class Config:
        from_attributes = True

TaxResponse = ResponseBase[Tax]
TaxListResponse = ResponseBase[list[Tax]]