from typing import Optional
from pydantic import BaseModel
from app.schemas.base import ResponseBase
from app.schemas.contact import Contact, ContactCreate
from app.schemas.address import Address, AddressCreate


class CustomerSummary(BaseModel):
    id: int
    weclapp_id: Optional[int] = None
    company: str

    class Config:
        from_attributes = True


CustomerSummaryResponse = ResponseBase[list[CustomerSummary]]


class CustomerBase(BaseModel):
    company: str
    email: Optional[str] = None
    website: Optional[str] = None
    internal_note: Optional[str] = None
    sales_channel_id: Optional[int] = None


class CustomerCreate(CustomerBase):
    contacts: list[ContactCreate] = []
    addresses: list[AddressCreate] = []


class CustomerUpdate(CustomerBase):
    contacts: list[ContactCreate] = []
    addresses: list[AddressCreate] = []


class Customer(CustomerBase):
    id: int
    contacts: list[Contact] = []
    addresses: list[Address] = []

    class Config:
        from_attributes = True


CustomerResponse = ResponseBase[Customer]
CustomerListResponse = ResponseBase[list[Customer]]
