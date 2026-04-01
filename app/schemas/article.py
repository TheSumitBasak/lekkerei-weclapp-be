from typing import Optional
from pydantic import BaseModel
from app.schemas.base import ResponseBase


class BomChildArticle(BaseModel):
    id: int
    article_number: str
    name: str

    class Config:
        from_attributes = True


class SalesBomItem(BaseModel):
    id: int
    quantity: Optional[float] = None
    sequence: Optional[int] = None
    child_article: Optional[BomChildArticle] = None

    class Config:
        from_attributes = True


class ArticleSummary(BaseModel):
    id: int
    article_number: str
    name: str
    is_active: bool
    description: Optional[str] = None
    sales_bill_of_materials_items: list[SalesBomItem] = []
    
    class Config:
        from_attributes = True


ArticleSummaryListResponse = ResponseBase[list[ArticleSummary]]
