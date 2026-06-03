from sqlalchemy import Boolean
from sqlalchemy import Text
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base import TimestampMixin
from app.db.session import Base

class SalesQuotationItemsTemplate(Base, TimestampMixin):
    __tablename__ = "sales_quotation_items_templates"

    id = Column(Integer, autoincrement=True, primary_key=True)
    group_id = Column(Integer, ForeignKey("sales_quotation_group_templates.id", ondelete="CASCADE"))
    
    sequence = Column(Integer, nullable=False)
    nr = Column(String(10), nullable=False)

    quantity= Column(Float, default=0)
    price = Column(Float, default=0)
    discount = Column(Float, default=0)
    tax = Column(Float, default=0)

    is_child = Column(Boolean, default=False)

    article_id = Column(Integer, ForeignKey("articles.id"))

    group = relationship("SalesQuotationGroupTemplate", foreign_keys=[group_id], back_populates="items")
    article = relationship("Article", foreign_keys=[article_id])