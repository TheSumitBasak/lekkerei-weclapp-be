from app.crud.article import get_article_bom_by_id
from fastapi import HTTPException
from app.schemas.article import ArticleBomListResponse
from app.crud.article import get_article_summary
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.article import ArticleSummaryListResponse
from app.api.dependencies import get_current_user

article_router = APIRouter()


@article_router.get("/summary", response_model=ArticleSummaryListResponse)
def search_articles(
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,name,sales_bill_of_materials_items"),
    # current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    articles = get_article_summary(db, search, is_active, 4, fields=field_list)
    return ArticleSummaryListResponse(message="Articles fetched successfully", data=articles)


@article_router.get("/{article_id}/sales-bill-of-materials", response_model=ArticleBomListResponse)
def get_article_bom(
    article_id: int,
    db: Session = Depends(get_db),
):
    bom = get_article_bom_by_id(db, article_id)
    if not bom:
        raise HTTPException(status_code=404, detail="Article BOM not found")
    return ArticleBomListResponse(message="Article BOM fetched successfully", data=bom)
