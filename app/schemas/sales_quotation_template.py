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
class SalesQuotationTemplateItemBase(BaseModel):
    sequence: int
    nr: str
    quantity: float = 0
    price: float = 0
    discount: float = 0
    tax: float = 0
    is_child: bool = False
    article_id: Optional[int] = None
    customer_note: Optional[str] = None


class SalesQuotationTemplateItemUpdate(SalesQuotationTemplateItemBase):
    id: Optional[int] = None


class SalesQuotationTemplateItem(SalesQuotationTemplateItemBase):
    id: int
    group_id: int
    article: Optional[ArticleShort] = None

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Groups
# ───────────────────────────────────────────
class SalesQuotationTemplateGroupBase(BaseModel):
    name: str
    sequence: int


class SalesQuotationTemplateGroupUpdate(SalesQuotationTemplateGroupBase):
    id: Optional[int] = None
    items: list[SalesQuotationTemplateItemUpdate] = []


class SalesQuotationTemplateGroup(SalesQuotationTemplateGroupBase):
    id: int
    sales_quotation_template_id: int
    items: list[SalesQuotationTemplateItem] = []

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Template (flat fields — no joins)
# ───────────────────────────────────────────
class SalesQuotationTemplateFields(BaseModel):
    id: int
    sqt_number: str
    name: str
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

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Template update body
# ───────────────────────────────────────────
class SalesQuotationTemplateUpdate(BaseModel):
    name: str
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
    groups: list[SalesQuotationTemplateGroupUpdate] = []


# ───────────────────────────────────────────
# Template (full with groups/items)
# ───────────────────────────────────────────
class SalesQuotationTemplate(SalesQuotationTemplateFields):
    groups: list[SalesQuotationTemplateGroup] = []

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Create-from-quotation request
# ───────────────────────────────────────────
class SalesQuotationTemplateFromQuotation(BaseModel):
    quotation_id: int
    version: int
    name: str


# ───────────────────────────────────────────
# Summary (lightweight — for search / dropdowns)
# ───────────────────────────────────────────
class SalesQuotationTemplateSummary(BaseModel):
    id: int
    sqt_number: str
    name: Optional[str] = None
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

    class Config:
        from_attributes = True


# ───────────────────────────────────────────
# Response wrappers
# ───────────────────────────────────────────
SalesQuotationTemplateResponse = ResponseBase[SalesQuotationTemplate]
SalesQuotationTemplateFieldsResponse = ResponseBase[SalesQuotationTemplateFields]
SalesQuotationTemplateSummaryResponse = ResponseBase[list[SalesQuotationTemplateSummary]]
