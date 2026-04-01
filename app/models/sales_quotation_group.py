from sqlalchemy.orm import relationship
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import Column
from app.db.base_class import TimestampMixin
from app.db.session import Base
from sqlalchemy import ForeignKey

class SalesQuotationGroup(Base, TimestampMixin):
    __tablename__ = "sales_quotation_groups"

    id = Column(Integer, autoincrement=True, primary_key=True)
    version_id = Column(Integer, ForeignKey("sales_quotation_versions.id", ondelete="CASCADE"))

    name = Column(String(50), nullable=False)
    sequence = Column(Integer, nullable=False)
    
    version = relationship("SalesQuotationVersion", foreign_keys=[version_id], back_populates="groups")
    items = relationship("SalesQuotationItems", back_populates="group", cascade="all, delete-orphan")