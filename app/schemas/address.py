from typing import Optional
from pydantic import BaseModel
from app.schemas.base import ResponseBase


class AddressBase(BaseModel):
    sequence: int
    billing_street: Optional[str] = None
    billing_zip_code: Optional[str] = None
    billing_city: Optional[str] = None
    billing_country: Optional[str] = None
    billing_email: Optional[str] = None
    shipping_street: Optional[str] = None
    shipping_zip_code: Optional[str] = None
    shipping_city: Optional[str] = None
    shipping_country: Optional[str] = None


class AddressCreate(AddressBase):
    pass


class AddressUpdate(AddressBase):
    pass


class Address(AddressBase):
    id: int

    class Config:
        from_attributes = True


AddressResponse = ResponseBase[Address]
AddressListResponse = ResponseBase[list[Address]]
