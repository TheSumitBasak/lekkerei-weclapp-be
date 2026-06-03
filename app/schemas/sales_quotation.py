from typing import Optional
from datetime import date
from pydantic import BaseModel
from app.schemas.base import ResponseBase


class ArticleShort(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Items
# ───────────────────────────────────────────
class SalesQuotationItemBase(BaseModel):
    sequence: int
    nr: str
    quantity: float = 0
    price: float = 0
    discount: float = 0
    tax: float = 0
    is_child: bool = False
    article_id: Optional[int] = None
    customer_note: Optional[str] = None


class SalesQuotationItemCreate(SalesQuotationItemBase):
    pass


class SalesQuotationItemUpdate(SalesQuotationItemBase):
    id: Optional[int] = None  # present when updating existing item


class SalesQuotationItem(SalesQuotationItemBase):
    id: int
    group_id: int
    article: Optional[ArticleShort] = None

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Groups
# ───────────────────────────────────────────
class SalesQuotationGroupBase(BaseModel):
    name: str
    sequence: int


class SalesQuotationGroupCreate(SalesQuotationGroupBase):
    items: list[SalesQuotationItemCreate] = []


class SalesQuotationGroupUpdate(SalesQuotationGroupBase):
    id: Optional[int] = None  # present when updating existing group
    items: list[SalesQuotationItemUpdate] = []


class SalesQuotationGroup(SalesQuotationGroupBase):
    id: int
    version_id: int
    items: list[SalesQuotationItem] = []

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Version
# ───────────────────────────────────────────
class ContactDetail(BaseModel):
    id: int
    primary_first_name: Optional[str] = None
    primary_last_name: Optional[str] = None
    primary_email: Optional[str] = None
    primary_phone: Optional[str] = None
    billing_first_name: Optional[str] = None
    billing_last_name: Optional[str] = None
    billing_email: Optional[str] = None
    billing_phone: Optional[str] = None

    class Config:
        from_attributes = True


class SalesQuotationVersionBase(BaseModel):
    sales_channel_id: Optional[int] = None
    date_of_delivery: date
    guests: int
    po_number: Optional[str] = None
    event_id: Optional[int] = None
    time_of_delivery: str
    stand_by_time: str
    quotation_date: date
    url1: Optional[str] = None
    url2: Optional[str] = None
    url3: Optional[str] = None
    url4: Optional[str] = None
    introductory_text: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    address_id: Optional[int] = None
    contact_id: Optional[int] = None


class SalesQuotationVersionCreate(SalesQuotationVersionBase):
    groups: list[SalesQuotationGroupCreate] = []


class SalesQuotationVersionUpdate(SalesQuotationVersionBase):
    groups: list[SalesQuotationGroupUpdate] = []


class SalesQuotationVersion(SalesQuotationVersionBase):
    id: int
    version_number: int
    is_latest_version: bool
    is_published: bool
    quotation_id: int
    customer_note: Optional[str] = None
    has_new_customer_note: bool = False
    published_snapshot: Optional[dict] = None
    pickup: Optional[str] = None
    pickup_date: Optional[date] = None
    pickup_time: Optional[str] = None
    address_id: Optional[int] = None
    contact_id: Optional[int] = None
    contact: Optional[ContactDetail] = None
    groups: list[SalesQuotationGroup] = []

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Quotation (top-level)
# ───────────────────────────────────────────
class SalesQuotationBase(BaseModel):
    customer_id: Optional[int] = None
    status: Optional[str] = "DRAFT"
    company: Optional[str] = None
    is_accepted: bool = False


class SalesQuotationCreate(SalesQuotationBase):
    """
    Pass `sales_quotation_template_id` to pre-populate the version from a
    template (groups + items are cloned automatically).  Any fields supplied
    in `version` override the corresponding template values.
    When no template is used, `version` is required as usual.
    """
    sales_quotation_template_id: Optional[int] = None
    version: Optional[SalesQuotationVersionCreate] = None


class SalesQuotationUpdate(SalesQuotationBase):
    pass


class SalesQuotation(SalesQuotationBase):
    id: int
    sq_number: str
    password: Optional[str] = None
    last_note_at: Optional[str] = None
    versions: list[SalesQuotationVersion] = []

    class Config:
        from_attributes = True


class AddressDetail(BaseModel):
    billing_street: Optional[str] = None
    billing_zip_code: Optional[str] = None
    billing_city: Optional[str] = None
    billing_country: Optional[str] = None
    billing_email: Optional[str] = None
    shipping_street: Optional[str] = None
    shipping_zip_code: Optional[str] = None
    shipping_city: Optional[str] = None
    shipping_country: Optional[str] = None

    class Config:
        from_attributes = True


class SalesQuotationDetail(SalesQuotationBase):
    """Single quotation with only the requested version attached."""
    id: int
    sq_number: str
    password: Optional[str] = None
    last_note_at: Optional[str] = None
    version: Optional[SalesQuotationVersion] = None
    customer_address: Optional[AddressDetail] = None
    customer_contact: Optional[ContactDetail] = None
    created_by_name: Optional[str] = None

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# List view
# ───────────────────────────────────────────
class SalesQuotationListItem(BaseModel):
    id: int
    sq_number: str
    customer_name: Optional[str] = None
    status: Optional[str] = None
    date_of_delivery: Optional[date] = None
    total_amount: float = 0
    has_unread_comments: bool = False
    created_by_name: Optional[str] = None
    is_accepted: bool = False

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Customer-facing schemas
# ───────────────────────────────────────────
class CustomerLookupRequest(BaseModel):
    event_name: str
    customer_name: str


class CustomerLookupResponse(BaseModel):
    quotation_id: int
    sq_number: str


class CustomerPasswordRequest(BaseModel):
    password: str


class CustomerPickupUpdate(BaseModel):
    pickup: Optional[str] = None
    pickup_date: Optional[date] = None
    pickup_time: Optional[str] = None


class CustomerNoteCreate(BaseModel):
    """Add a comment. target = 'item' or 'version', target_id = the item/version id."""
    target: str  # "item" | "version"
    target_id: int
    note: str


class ItemNoteUpdate(BaseModel):
    """Simple payload to patch only the customer_note of a single item."""
    note: Optional[str] = None


class ItemNoteResponse(BaseModel):
    id: int
    group_id: int
    sequence: int
    nr: str
    customer_note: Optional[str] = None

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Customer summary (for search / dropdowns)
# ───────────────────────────────────────────
class CustomerShippingAddress(BaseModel):
    shipping_street: Optional[str] = None
    shipping_zip_code: Optional[str] = None
    shipping_city: Optional[str] = None
    shipping_country: Optional[str] = None

    class Config:
        from_attributes = True


class SalesQuotationCustomerSummary(BaseModel):
    id: int
    sq_number: str
    customer_name: Optional[str] = None
    shipping_address: Optional[CustomerShippingAddress] = None
    created_by_name: Optional[str] = None
    is_accepted: bool = False

    class Config:
        from_attributes = True




# ───────────────────────────────────────────
# Response wrappers
# ───────────────────────────────────────────
SalesQuotationResponse = ResponseBase[SalesQuotation]
SalesQuotationDetailResponse = ResponseBase[SalesQuotationDetail]
SalesQuotationListResponse = ResponseBase[list[SalesQuotationListItem]]
SalesQuotationVersionResponse = ResponseBase[SalesQuotationVersion]
CustomerLookupDataResponse = ResponseBase[CustomerLookupResponse]
ItemNoteUpdateResponse = ResponseBase[ItemNoteResponse]
SalesQuotationCustomerSummaryResponse = ResponseBase[list[SalesQuotationCustomerSummary]]

