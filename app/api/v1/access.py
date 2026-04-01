from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.schemas.access import AccessInDB
from app.schemas.base import ResponseBase
from app.crud.access import get_all_accesses
from app.api.dependencies import get_current_user

access_router = APIRouter()

AccessListResponse = ResponseBase[list[AccessInDB]]


@access_router.get("/", response_model=AccessListResponse)
def list_accesses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accesses = get_all_accesses(db)
    return AccessListResponse(message="Accesses fetched successfully", data=accesses)
