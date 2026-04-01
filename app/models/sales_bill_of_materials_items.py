from app.db.session import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, Date, ForeignKey, JSON
from app.db.base_class import TimestampMixin
from sqlalchemy.orm import relationship

class SalesBillOfMaterialsItem(Base, TimestampMixin):
    __tablename__ = "sales_bill_of_materials_items"

    id = Column(Integer, primary_key=True, autoincrement=True)

    parent_article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))
    child_article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))

    parent_article = relationship("Article", foreign_keys="[SalesBillOfMaterialsItem.parent_article_id]")
    child_article = relationship("Article", foreign_keys="[SalesBillOfMaterialsItem.child_article_id]")

    quantity = Column(Float)
    sequence = Column(Integer)