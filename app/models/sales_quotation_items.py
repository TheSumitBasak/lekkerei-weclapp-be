from sqlalchemy import Boolean
from sqlalchemy import Text
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base_class import TimestampMixin
from app.db.session import Base

class SalesQuotationItems(Base, TimestampMixin):
    __tablename__ = "sales_quotation_items"

    id = Column(Integer, autoincrement=True, primary_key=True)
    group_id = Column(Integer, ForeignKey("sales_quotation_groups.id", ondelete="CASCADE"))
    
    sequence = Column(Integer, nullable=False)
    nr = Column(String(10), nullable=False)

    quantity= Column(Float, default=0)
    price = Column(Float, default=0)
    discount = Column(Float, default=0)
    tax = Column(Float, default=0)

    is_child = Column(Boolean, default=False)

    article_id = Column(Integer, ForeignKey("articles.id"))

    customer_note = Column(Text, nullable=True)
    
    group = relationship("SalesQuotationGroup", foreign_keys=[group_id], back_populates="items")
    article = relationship("Article", foreign_keys=[article_id])