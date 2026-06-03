from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.unit import Unit
from app.models.user import User
from app.schemas.unit import UnitCreate, UnitUpdate, UnitResponse, UnitListResponse
from app.crud.unit import (
    get_unit_by_id,
    get_all_units,
    create_unit,
    update_unit,
    delete_unit,
)
from app.api.dependencies import RequireAccess
from app.utils.weclapp import weclapp_post

unit_router = APIRouter()


@unit_router.get("/", response_model=UnitListResponse)
def list_units(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,unit,description_de"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/article-units")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    units = get_all_units(db, fields=field_list)
    return UnitListResponse(message="Units fetched successfully", data=units)


@unit_router.get("/{id}", response_model=UnitResponse)
def get_unit(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/article-units")), db: Session = Depends(get_db)):
    unit = get_unit_by_id(db, id)
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    return UnitResponse(message="Unit fetched successfully", data=unit)


@unit_router.post("/", response_model=UnitResponse)
def create(data: UnitCreate, current_user: User = Depends(RequireAccess("/dashboard/settings/article-units")), db: Session = Depends(get_db)):
    try:
        result = weclapp_post("/unit", {"name": data.unit, "description": data.description_de})
        weclapp_id = int(result["id"])
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weclapp unit creation failed: {str(e)}")
    unit = Unit(weclapp_id=weclapp_id, unit=data.unit, description_de=data.description_de, description_en=data.description_en)
    unit = create_unit(db, unit)
    return UnitResponse(message="Unit created successfully", data=unit)


@unit_router.put("/{id}", response_model=UnitResponse)
def update(id: int, data: UnitUpdate, current_user: User = Depends(RequireAccess("/dashboard/settings/article-units")), db: Session = Depends(get_db)):
    unit = get_unit_by_id(db, id)
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    for key, value in data.model_dump().items():
        setattr(unit, key, value)
    unit = update_unit(db, unit)
    return UnitResponse(message="Unit updated successfully", data=unit)


@unit_router.delete("/{id}", response_model=UnitResponse)
def delete(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/article-units")), db: Session = Depends(get_db)):
    unit = get_unit_by_id(db, id)
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    unit = delete_unit(db, unit)
    return UnitResponse(message="Unit deleted successfully", data=unit)

