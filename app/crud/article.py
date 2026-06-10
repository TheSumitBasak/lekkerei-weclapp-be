from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.article import Article
from app.models.sales_bill_of_materials_items import SalesBillOfMaterialsItem
from app.utils.query_fields import fields_to_load_only


def get_article_by_id(db: Session, id: int) -> Article:
    return db.execute(select(Article).where(Article.id == id)).scalar_one_or_none()


def get_article_bom_by_id(db: Session, article_id: int) -> list[SalesBillOfMaterialsItem]:
    """
    Return all SalesBillOfMaterialsItems for the given parent article,
    ordered by sequence ascending, with the child article eagerly loaded.
    """
    return db.execute(
        select(SalesBillOfMaterialsItem)
        .where(SalesBillOfMaterialsItem.parent_article_id == article_id)
        .options(
            load_only(
                SalesBillOfMaterialsItem.id,
                SalesBillOfMaterialsItem.quantity,
                SalesBillOfMaterialsItem.sequence,
                SalesBillOfMaterialsItem.child_article_id,
            ),
            selectinload(SalesBillOfMaterialsItem.child_article).options(
                load_only(Article.id, Article.article_number, Article.name)
            ),
        )
        .order_by(SalesBillOfMaterialsItem.sequence.asc())
    ).scalars().all()


def get_article_by_weclapp_id(db: Session, weclapp_id: int) -> Article:
    return db.execute(select(Article).where(Article.weclapp_id == weclapp_id)).scalar_one_or_none()


def get_all_articles(db: Session) -> list[Article]:
    return db.execute(select(Article)).scalars().all()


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
    limit: Optional[int] = None,
    fields: Optional[list[str]] = None,
) -> list[Article]:
    stmt = select(Article).options(
        load_only(
            Article.id,
            Article.article_number,
            Article.name,
            Article.description,
            Article.article_type,
        )
    )

    if search:
        stmt = stmt.where(Article.name.ilike(f"%{search}%"))
    if is_active is not None:
        stmt = stmt.where(Article.is_active == is_active)
    if limit:
        stmt = stmt.limit(limit)

    return db.execute(stmt).scalars().all()
