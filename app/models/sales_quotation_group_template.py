from sqlalchemy.orm import relationship
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base import TimestampMixin
from app.db.session import Base
from sqlalchemy import ForeignKey

class SalesQuotationGroupTemplate(Base, TimestampMixin):
    __tablename__ = "sales_quotation_group_templates"

    id = Column(Integer, autoincrement=True, primary_key=True)
    sales_quotation_template_id = Column(Integer, ForeignKey("sales_quotation_templates.id", ondelete="CASCADE"))

    name = Column(String(50), nullable=False)
    sequence = Column(Integer, nullable=False)
    
    sales_quotation_template = relationship("SalesQuotationTemplate", foreign_keys=[sales_quotation_template_id], back_populates="groups")
    items = relationship("SalesQuotationItemsTemplate", back_populates="group", cascade="all, delete-orphan")