from sqlalchemy import Column, Enum, Integer, String, Float, Boolean, Table, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.enum import ArticleType
from app.db.session import Base
from app.db.base import TimestampMixin
from typing import Optional, Any, TYPE_CHECKING


if TYPE_CHECKING:
    from app.models.unit import Unit
    from app.models.sales_bill_of_materials_items import SalesBillOfMaterialsItem
    from app.models.additives import Additives
    from app.models.allergen import Allergen
    from app.models.article_category import ArticleCategory
    from app.models.merchandise_category import MerchandiseCategory
    from app.models.sales_price_taxes import SalesPriceTaxes
    from app.models.article_tags import ArticleTags
    from app.models.article_production_steps import ArticleProductionStep
    from app.models.supplier_source import SupplierSource

   
article_tag_association_table = Table(
    "article_tag_association", Base.metadata,    
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("article_tags.id", ondelete="CASCADE"), primary_key=True)
)

allergen_article_association_table = Table(
    "allergen_article_association", Base.metadata,    
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("allergen_id", Integer, ForeignKey("allergens.id", ondelete="CASCADE"), primary_key=True)
)

additive_article_association_table = Table(
    "additive_article_association", Base.metadata,    
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("additive_id", Integer, ForeignKey("additives.id", ondelete="CASCADE"), primary_key=True)
)

class Article(Base, TimestampMixin):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weclapp_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)

    # Master data
    article_number: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    article_image: Mapped[Optional[str]] = mapped_column(String(255))

    # Article descriptions
    short_text_1: Mapped[Optional[str]] = mapped_column(String(255))
    short_text_2: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    internal_note: Mapped[Optional[str]] = mapped_column(Text)
    long_text: Mapped[Optional[str]] = mapped_column(Text)

    tags: Mapped[Optional[Any]] = mapped_column(JSON)

    base_unit_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("units.id", ondelete="SET NULL"))

    is_active: Mapped[Optional[bool]] = mapped_column(Boolean, default=True)
    article_type: Mapped[Optional[ArticleType]] = mapped_column(Enum(ArticleType, name="article_type_enum"))

    is_delivery_note: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_sales_article: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_production: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_rezept: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_webshop: Mapped[Optional[bool]] = mapped_column(Boolean)

    pro_qty: Mapped[Optional[float]] = mapped_column(Float)
    pro_gn_qty: Mapped[Optional[float]] = mapped_column(Float)

    base_unit: Mapped[Optional["Unit"]] = relationship("Unit", foreign_keys="[Article.base_unit_id]")

    # BOM / Production items
    sales_bill_of_materials_items: Mapped[list["SalesBillOfMaterialsItem"]] = relationship(
        "SalesBillOfMaterialsItem",
        foreign_keys="[SalesBillOfMaterialsItem.parent_article_id]",
        back_populates="parent_article",
        cascade="all, delete-orphan"
    )

    # Phase - 2
    bill_of_material_part_delivery: Mapped[bool] = mapped_column(Boolean, default=False)
    subitems_price_for_sales: Mapped[bool] = mapped_column(Boolean, default=False)
    subitems_cost_in_sales: Mapped[bool] = mapped_column(Boolean, default=False)
    subitems_price_for_purchase: Mapped[bool] = mapped_column(Boolean, default=False)

    total_cost_price: Mapped[Optional[float]] = mapped_column(Float)
    total_subitem_price: Mapped[Optional[float]] = mapped_column(Float)
    sales_price: Mapped[Optional[float]] = mapped_column(Float)

    image_url: Mapped[Optional[str]] = mapped_column(Text)

    article_category_id:Mapped[Optional[Integer]] = mapped_column(ForeignKey("article_categories.id"))
    merchandise_category_id:Mapped[Optional[Integer]] = mapped_column(ForeignKey("merchandise_categories.id"))

    # METADATA
    sold:Mapped[Optional[bool]] = mapped_column(Boolean)
    sold_price:Mapped[Optional[float]] = mapped_column(Float)

    sales_price_taxes: Mapped[list["SalesPriceTaxes"]] = relationship("SalesPriceTaxes", back_populates="article", cascade="all, delete-orphan")
    
    article_category: Mapped[Optional["ArticleCategory"]] = relationship("ArticleCategory")
    article_tags: Mapped[list["ArticleTags"]] = relationship("ArticleTags", secondary=article_tag_association_table, back_populates="articles")
    merchandise_category: Mapped[Optional["MerchandiseCategory"]] = relationship("MerchandiseCategory")
    
    allergens: Mapped[list["Allergen"]] = relationship("Allergen", secondary=allergen_article_association_table, back_populates="articles")
    additives: Mapped[list["Additives"]] = relationship("Additives", secondary=additive_article_association_table, back_populates="articles")

    production_steps: Mapped[list["ArticleProductionStep"]] = relationship("ArticleProductionStep", back_populates="article", cascade="all, delete-orphan")
    supplier_sources: Mapped[list["SupplierSource"]] = relationship("SupplierSource", back_populates="article", cascade="all, delete-orphan")
