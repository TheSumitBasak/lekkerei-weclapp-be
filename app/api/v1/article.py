from app.crud.article import get_article_summary
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.article import ArticleSummaryListResponse
from app.api.dependencies import get_current_user

article_router = APIRouter()


@article_router.get("/summary", response_model=ArticleSummaryListResponse)
def search_articles(
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    # current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    articles = get_article_summary(db, search, is_active, 4)
    return ArticleSummaryListResponse(message="Articles fetched successfully", data=articles)
