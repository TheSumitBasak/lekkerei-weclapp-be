from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey
from app.db.base import TimestampMixin
from app.db.session import Base
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.sales_quotation_template import SalesQuotationTemplate
    from app.models.sales_quotation_items_template import SalesQuotationItemsTemplate


class SalesQuotationGroupTemplate(Base, TimestampMixin):
    __tablename__ = "sales_quotation_group_templates"

    id: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    sales_quotation_template_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("sales_quotation_templates.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)

    sales_quotation_template: Mapped[Optional["SalesQuotationTemplate"]] = relationship("SalesQuotationTemplate", foreign_keys=[sales_quotation_template_id], back_populates="groups")
    items: Mapped[list["SalesQuotationItemsTemplate"]] = relationship("SalesQuotationItemsTemplate", back_populates="group", cascade="all, delete-orphan")
