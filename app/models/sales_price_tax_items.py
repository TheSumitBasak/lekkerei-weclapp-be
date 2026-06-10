from app.db.session import Base
from sqlalchemy import Integer, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import TimestampMixin
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.sales_channel import SalesChannel
    from app.models.sales_price_taxes import SalesPriceTaxes


class SalesPriceTaxItems(Base, TimestampMixin):
    __tablename__ = "sales_price_tax_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    sales_channel_id: Mapped[int] = mapped_column(Integer, ForeignKey("sales_channels.id"))
    sales_tax_id: Mapped[int] = mapped_column(Integer, ForeignKey("sales_price_taxes.id"))


    sales_channel: Mapped[Optional["SalesChannel"]] = relationship("SalesChannel")
    sales_tax: Mapped[Optional["SalesPriceTaxes"]] = relationship("SalesPriceTaxes", back_populates="tax_items")
