from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.tax import Tax
from app.models.user import User
from app.schemas.tax import TaxCreate, TaxUpdate, TaxResponse, TaxListResponse
from app.crud.tax import (
    get_tax_by_id,
    get_all_taxes,
    create_tax,
    update_tax,
    delete_tax,
)
from app.api.dependencies import RequireAccess
from app.utils.weclapp import weclapp_post

tax_router = APIRouter()


@tax_router.get("/", response_model=TaxListResponse)
def list_taxes(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,name,percentage"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    taxes = get_all_taxes(db, fields=field_list)
    return TaxListResponse(message="Taxes fetched successfully", data=taxes)


@tax_router.get("/{id}", response_model=TaxResponse)
def get_tax(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    tax = get_tax_by_id(db, id)
    if not tax:
        raise HTTPException(status_code=404, detail="Tax not found")
    return TaxResponse(message="Tax fetched successfully", data=tax)


@tax_router.post("/", response_model=TaxResponse)
def create(data: TaxCreate, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    try:
        result = weclapp_post("/tax", {"name": data.name, "taxValue": str(data.percentage)})
        weclapp_id = int(result["id"])
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weclapp tax creation failed: {str(e)}")
    tax = Tax(weclapp_id=weclapp_id, name=data.name, percentage=data.percentage)
    tax = create_tax(db, tax)
    return TaxResponse(message="Tax created successfully", data=tax)


@tax_router.put("/{id}", response_model=TaxResponse)
def update(id: int, data: TaxUpdate, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    tax = get_tax_by_id(db, id)
    if not tax:
        raise HTTPException(status_code=404, detail="Tax not found")
    for key, value in data.model_dump().items():
        setattr(tax, key, value)
    tax = update_tax(db, tax)
    return TaxResponse(message="Tax updated successfully", data=tax)


@tax_router.delete("/{id}", response_model=TaxResponse)
def delete(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/taxes")), db: Session = Depends(get_db)):
    tax = get_tax_by_id(db, id)
    if not tax:
        raise HTTPException(status_code=404, detail="Tax not found")
    tax = delete_tax(db, tax)
    return TaxResponse(message="Tax deleted successfully", data=tax)

