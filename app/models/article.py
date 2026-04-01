from sqlalchemy import Enum
from app.core.enum import ArticleType
from app.db.session import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, Date, ForeignKey, JSON
from app.db.base_class import TimestampMixin
from sqlalchemy.orm import relationship

class Article(Base, TimestampMixin):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    weclapp_id = Column(Integer, unique=True, nullable=True)

    # Master data
    article_number = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    article_image = Column(String(255))

    # Article descriptions
    short_text_1 = Column(String(255))
    short_text_2 = Column(String(255))
    description = Column(Text)
    internal_note = Column(Text)
    long_text = Column(Text)

    tags = Column(JSON)

    base_unit_id = Column(Integer, ForeignKey("units.id", ondelete="SET NULL"))

    is_active = Column(Boolean, default=True)
    article_type = Column(Enum(ArticleType, name="article_type_enum"))

    is_delivery_note = Column(Boolean)
    is_sales_article = Column(Boolean)
    is_production = Column(Boolean)
    is_rezept = Column(Boolean)
    is_webshop = Column(Boolean)

    pro_qty = Column(Float)
    pro_gn_qty = Column(Float)

    base_unit = relationship("Unit", foreign_keys="[Article.base_unit_id]")
    
    # BOM / Production items
    sales_bill_of_materials_items = relationship(
        "SalesBillOfMaterialsItem",
        foreign_keys="[SalesBillOfMaterialsItem.parent_article_id]",
        back_populates="parent_article",
        cascade="all, delete-orphan"
    )
