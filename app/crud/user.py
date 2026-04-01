from sqlalchemy.orm import Session
from app.models.user import User

def get_all_users(db: Session) -> list[User]:
    return db.query(User).all()

def get_user_by_id(db: Session, id: int) -> User:
    return db.query(User).filter(User.id == id).first()

def get_user_by_email(db: Session, email: str) -> User:
    return db.query(User).filter(User.email == email).first()

def create_user(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def update_user(db: Session, user: User) -> User:
    db.commit()
    db.refresh(user)
    return user

def delete_user(db: Session, user: User) -> User:
    db.delete(user)
    db.commit()
    return user

def authenticate(db: Session, data: LoginRequest) -> User | None:
    user = get_user_by_email(db, data.email)
    if not user or not user.compare_password(data.password):
        return None
    return user


