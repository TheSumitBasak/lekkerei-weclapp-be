from typing import Optional
from sqlalchemy.orm import Session, load_only, selectinload
from app.models.article import Article
from app.models.sales_bill_of_materials_items import SalesBillOfMaterialsItem
from app.utils.query_fields import fields_to_load_only


def get_article_by_id(db: Session, id: int) -> Article:
    return db.query(Article).filter(Article.id == id).first()


def get_article_bom_by_id(db: Session, article_id: int) -> list[SalesBillOfMaterialsItem]:
    """
    Return all SalesBillOfMaterialsItems for the given parent article,
    ordered by sequence ascending, with the child article eagerly loaded.
    """
    return (
        db.query(SalesBillOfMaterialsItem)
        .filter(SalesBillOfMaterialsItem.parent_article_id == article_id)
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
        .all()
    )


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
    limit: Optional[int] = None,
    fields: Optional[list[str]] = None,
) -> list[Article]:
    query = db.query(Article).options(
        load_only(
            Article.id,
            Article.article_number,
            Article.name,
            Article.description,
            Article.article_type,
        )
    )

    if search:
        query = query.filter(Article.name.ilike(f"%{search}%"))
    if is_active is not None:
        query = query.filter(Article.is_active == is_active)
    if limit:
        query = query.limit(limit)

    return query.all()