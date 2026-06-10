from sqlalchemy import Index, Integer, String, DateTime, event, inspect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base
from app.db.base import TimestampMixin
from datetime import datetime
from typing import Optional, TYPE_CHECKING
import bcrypt

if TYPE_CHECKING:
    from app.models.access import Access


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    reset_password_token: Mapped[Optional[str]] = mapped_column(String(255))
    reset_password_token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    accesses: Mapped[list["Access"]] = relationship("Access", secondary="user_access")

    __table_args__ = (
        Index("idx_user_email_hash", "email", mysql_using="hash"),
    )

    def encrypt_password(self, raw_password: str) -> None:
        salt = bcrypt.gensalt()
        self.password = bcrypt.hashpw(raw_password.encode(), salt).decode()

    def compare_password(self, raw_password: str) -> bool:
        return bcrypt.checkpw(raw_password.encode(), self.password.encode())


@event.listens_for(User, "before_insert")
def encrypt_on_insert(mapper, connection, target):
    if target.password and not target.password.startswith("$2b$"):
        target.encrypt_password(target.password)


@event.listens_for(User, "before_update")
def encrypt_on_update(mapper, connection, target):
    history = inspect(target).attrs.password.history
    if history.has_changes() and history.added:
        new_value = history.added[0]
        if new_value and not new_value.startswith("$2b$"):
            target.encrypt_password(new_value)
