from sqlalchemy import Index
import bcrypt
from sqlalchemy import Column, Integer, String, DateTime, event, inspect
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.db.base_class import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    password = Column(String(255), nullable=False)

    # Reset password
    reset_password_token = Column(String(255), nullable=True)
    reset_password_token_expires_at = Column(DateTime, nullable=True)

    # Relationships
    accesses = relationship("Access", secondary="user_access")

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
