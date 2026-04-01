from typing import Optional
from pydantic import BaseModel
from app.schemas.base import ResponseBase


class ContactBase(BaseModel):
    sequence: int
    primary_first_name: Optional[str] = None
    primary_last_name: Optional[str] = None
    primary_email: Optional[str] = None
    primary_phone: Optional[str] = None
    billing_first_name: Optional[str] = None
    billing_last_name: Optional[str] = None
    billing_email: Optional[str] = None
    billing_phone: Optional[str] = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(ContactBase):
    pass


class Contact(ContactBase):
    id: int

    class Config:
        from_attributes = True


ContactResponse = ResponseBase[Contact]
ContactListResponse = ResponseBase[list[Contact]]
