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
    description: Optional[str] = None
    article_type: Optional[str] = None

    class Config:
        from_attributes = True


ArticleSummaryListResponse = ResponseBase[list[ArticleSummary]]


class ArticleBomResponse(BaseModel):
    """Flat BOM item returned for GET /articles/{id}/bom."""
    id: int
    sequence: Optional[int] = None
    quantity: Optional[float] = None
    child_article_id: Optional[int] = None
    child_article: Optional[BomChildArticle] = None

    class Config:
        from_attributes = True


ArticleBomListResponse = ResponseBase[list[ArticleBomResponse]]
