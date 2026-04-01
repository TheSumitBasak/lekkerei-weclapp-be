from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.crud.user import get_user_by_id


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


class RequireAccess:
    """Dependency that checks if the current user has a specific access URL."""

    def __init__(self, access_url: str):
        self.access_url = access_url

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        user_access_urls = [access.url for access in current_user.accesses]
        if self.access_url not in user_access_urls:
            raise HTTPException(status_code=403, detail="Forbidden: insufficient permissions")
        return current_user
