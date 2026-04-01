from sqlalchemy.orm import selectinload
from app.models.sales_bill_of_materials_items import SalesBillOfMaterialsItem
from sqlalchemy.orm import joinedload
from typing import Optional
from sqlalchemy.orm import Session
from app.models.article import Article


def get_article_by_id(db: Session, id: int) -> Article:
    return db.query(Article).filter(Article.id == id).first()


def get_article_by_weclapp_id(db: Session, weclapp_id: int) -> Article:
    return db.query(Article).filter(Article.weclapp_id == weclapp_id).first()


def get_all_articles(db: Session) -> list[Article]:
    return db.query(Article).all()


def create_article(db: Session, article: Article) -> Article:
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def update_article(db: Session, article: Article) -> Article:
    db.commit()
    db.refresh(article)
    return article


def delete_article(db: Session, article: Article) -> Article:
    db.delete(article)
    db.commit()
    return article

def get_article_summary(
    db: Session,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    limit: Optional[int] = None
) -> list[Article]:

    query = db.query(Article).options(
        selectinload(Article.sales_bill_of_materials_items)
        .selectinload(SalesBillOfMaterialsItem.child_article)
    )

    if search:
        query = query.filter(Article.name.ilike(f"%{search}%"))

    if is_active is not None:
        query = query.filter(Article.is_active == is_active)

    if limit:
        query = query.limit(limit)

    return query.all()