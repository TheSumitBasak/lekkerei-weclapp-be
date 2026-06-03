from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.api.dependencies import RequireAccess
from app.schemas.sales_quotation_template import (
    SalesQuotationTemplateFromQuotation,
    SalesQuotationTemplateUpdate,
    SalesQuotationTemplateResponse,
    SalesQuotationTemplateFieldsResponse,
    SalesQuotationTemplateSummaryResponse,
)
from app.crud.sales_quotation_template import (
    get_next_sqt_number,
    get_template_by_id,
    get_template_by_id_flat,
    update_template,
    delete_template,
    create_template_from_version,
    sync_template_groups_and_items,
    duplicate_template,
)
from app.crud.sales_quotation import get_version_by_number

sales_quotation_template_router = APIRouter()

ACCESS = "/dashboard/quotations"


# ─────────────────────────────────────────
# SUMMARY (lightweight — for search / dropdowns)
# GET /quotation-templates/summary?search=...
# ─────────────────────────────────────────
@sales_quotation_template_router.get("/summary", response_model=SalesQuotationTemplateSummaryResponse)
def list_templates_summary(
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    from app.models.sales_quotation_template import SalesQuotationTemplate
    query = db.query(SalesQuotationTemplate)
    if search:
        query = query.filter(
            SalesQuotationTemplate.name.ilike(f"%{search}%") |
            SalesQuotationTemplate.sqt_number.ilike(f"%{search}%")
        )
    templates = query.limit(4).all()
    return SalesQuotationTemplateSummaryResponse(message="Templates fetched successfully", data=templates)


# ─────────────────────────────────────────
# CREATE from quotation
# POST /quotation-templates/from-quotation
# Body: { quotation_id, version }
# ─────────────────────────────────────────
@sales_quotation_template_router.post("/from-quotation", response_model=SalesQuotationTemplateResponse)
def create_from_quotation(
    data: SalesQuotationTemplateFromQuotation,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    version = get_version_by_number(db, data.quotation_id, data.version)
    if not version:
        raise HTTPException(status_code=404, detail="Quotation version not found")

    sqt_number = get_next_sqt_number(db)
    template = create_template_from_version(db, version, data.name, sqt_number)
    db.commit()
    template = get_template_by_id(db, template.id)
    return SalesQuotationTemplateResponse(message="Template created successfully", data=template)


# ─────────────────────────────────────────
# GET full (with groups / items / article joins)
# GET /quotation-templates/{id}
# ─────────────────────────────────────────
@sales_quotation_template_router.get("/{id}", response_model=SalesQuotationTemplateResponse)
def get_template(
    id: int,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    template = get_template_by_id(db, id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return SalesQuotationTemplateResponse(message="Template fetched successfully", data=template)


# ─────────────────────────────────────────
# GET flat fields only (no joins)
# GET /quotation-templates/{id}/fields
# ─────────────────────────────────────────
@sales_quotation_template_router.get("/{id}/fields", response_model=SalesQuotationTemplateFieldsResponse)
def get_template_fields(
    id: int,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    template = get_template_by_id_flat(db, id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return SalesQuotationTemplateFieldsResponse(message="Template fields fetched successfully", data=template)


# ─────────────────────────────────────────
# UPDATE template + groups + items
# PUT /quotation-templates/{id}
# ─────────────────────────────────────────
@sales_quotation_template_router.put("/{id}", response_model=SalesQuotationTemplateResponse)
def update(
    id: int,
    data: SalesQuotationTemplateUpdate,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    template = get_template_by_id(db, id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    template.sales_channel_id = data.sales_channel_id
    template.date_of_delivery = data.date_of_delivery
    template.guests = data.guests
    template.po_number = data.po_number
    template.event_id = data.event_id
    template.time_of_delivery = data.time_of_delivery
    template.stand_by_time = data.stand_by_time
    template.quotation_date = data.quotation_date
    template.url1 = data.url1
    template.url2 = data.url2
    template.url3 = data.url3
    template.url4 = data.url4
    template.introductory_text = data.introductory_text
    template.name = data.name
    template.email = data.email

    sync_template_groups_and_items(db, template, data.groups)

    db.commit()
    db.refresh(template)
    template = get_template_by_id(db, template.id)
    return SalesQuotationTemplateResponse(message="Template updated successfully", data=template)


# ─────────────────────────────────────────
# DUPLICATE template
# POST /quotation-templates/{id}/duplicate
# ─────────────────────────────────────────
@sales_quotation_template_router.post("/{id}/duplicate", response_model=SalesQuotationTemplateResponse)
def duplicate(
    id: int,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    template = get_template_by_id(db, id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    new_t = duplicate_template(db, template)
    db.commit()
    new_t = get_template_by_id(db, new_t.id)
    return SalesQuotationTemplateResponse(message="Template duplicated successfully", data=new_t)


# ─────────────────────────────────────────
# DELETE template
# DELETE /quotation-templates/{id}
# ─────────────────────────────────────────
@sales_quotation_template_router.delete("/{id}", response_model=SalesQuotationTemplateResponse)
def delete(
    id: int,
    current_user: User = Depends(RequireAccess(ACCESS)),
    db: Session = Depends(get_db),
):
    template = get_template_by_id(db, id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    template = delete_template(db, template)
    return SalesQuotationTemplateResponse(message="Template deleted successfully", data=template)
