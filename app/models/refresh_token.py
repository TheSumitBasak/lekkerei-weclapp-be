import secrets
from sqlalchemy import Index
from sqlalchemy import ForeignKey
from sqlalchemy import Column, Integer, String, DateTime
from app.db.session import Base

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    token = Column(String(64), primary_key=True, default=lambda: secrets.token_hex(32))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime)

    __table_args__ = (
        Index("idx_refresh_token_hash", "token", mysql_using="hash"),
    )
