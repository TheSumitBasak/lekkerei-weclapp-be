from typing import Optional
from app.schemas.base import ResponseBase
from pydantic import BaseModel

class UnitBase(BaseModel):
    unit: Optional[str] = None
    description_de: Optional[str] = None
    description_en: Optional[str] = None

class UnitCreate(UnitBase):
    pass

class UnitUpdate(UnitBase):
    pass

class Unit(UnitBase):
    id: int

    class Config:
        from_attributes = True

UnitResponse = ResponseBase[Unit]
UnitListResponse = ResponseBase[list[Unit]]