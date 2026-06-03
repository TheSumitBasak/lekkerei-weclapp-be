from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.schemas.number_range import NumberRangeCreate, NumberRangeUpdate, NumberRangeResponse, NumberRangeListResponse
from app.crud.number_range import (
    get_number_range_by_id,
    get_all_number_ranges,
    create_number_range,
    update_number_range,
    delete_number_range,
)
from app.api.dependencies import RequireAccess
from app.models.number_range import NumberRange

number_range_router = APIRouter()


@number_range_router.get("/", response_model=NumberRangeListResponse)
def list_number_ranges(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,name,percentage"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    number_ranges = get_all_number_ranges(db, fields=field_list)
    return NumberRangeListResponse(message="Number ranges fetched successfully", data=number_ranges)


@number_range_router.get("/{id}", response_model=NumberRangeResponse)
def get_number_range(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    number_range = get_number_range_by_id(db, id)
    if not number_range:
        raise HTTPException(status_code=404, detail="Number range not found")
    return NumberRangeResponse(message="Number range fetched successfully", data=number_range)


@number_range_router.post("/", response_model=NumberRangeResponse)
def create(data: NumberRangeCreate, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    numberRange = NumberRange(
        name=data.name,
        prefix=data.prefix,
        start_date=data.start_date,
        end_date=data.end_date,
        start_number=data.start_number,
        current_number=data.start_number,
    )
    number_range = create_number_range(db, numberRange)
    return NumberRangeResponse(message="Number range created successfully", data=number_range)


@number_range_router.put("/{id}", response_model=NumberRangeResponse)
def update(id: int, data: NumberRangeUpdate, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    number_range = get_number_range_by_id(db, id)
    if not number_range:
        raise HTTPException(status_code=404, detail="Number range not found")
    for key, value in data.model_dump().items():
        setattr(number_range, key, value)
    number_range = update_number_range(db, number_range)
    return NumberRangeResponse(message="Number range updated successfully", data=number_range)


@number_range_router.delete("/{id}", response_model=NumberRangeResponse)
def delete(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    number_range = get_number_range_by_id(db, id)
    if not number_range:
        raise HTTPException(status_code=404, detail="Number range not found")
    number_range = delete_number_range(db, number_range)
    return NumberRangeResponse(message="Number range deleted successfully", data=number_range)

