from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.models.sales_quotation import SalesQuotation as SalesQuotationModel
from app.models.sales_quotation_version import SalesQuotationVersion as SalesQuotationVersionModel
from app.models.sales_quotation_group import SalesQuotationGroup as SalesQuotationGroupModel
from app.models.sales_quotation_items import SalesQuotationItems as SalesQuotationItemsModel
from app.api.dependencies import RequireAccess
from app.utils.firebase import upload_file, delete_file_by_url
from app.schemas.sales_quotation import (
    SalesQuotationCreate,
    SalesQuotationUpdate,
    SalesQuotationResponse,
    SalesQuotationDetailResponse,
    SalesQuotationListResponse,
    SalesQuotationVersionCreate,
    SalesQuotationVersionUpdate,
    SalesQuotationVersionResponse,
    CustomerLookupRequest,
    CustomerLookupDataResponse,
    CustomerLookupResponse,
    CustomerPasswordRequest,
    CustomerPickupUpdate,
    CustomerNoteCreate,
)
from app.crud.sales_quotation import (
    get_next_sq_number,
    get_quotation_by_id,
    create_quotation,
    update_quotation,
    delete_quotation,
    get_all_quotations,
    get_version_by_id,
    get_version_by_number,
    get_latest_version,
    get_published_version,
    create_version_from_source,
    sync_groups_and_items,
    duplicate_quotation,
    lookup_quotation_for_customer,
    verify_quotation_password,
    build_version_snapshot,
)

# ═══════════════════════════════════════════
# Admin router
# ═══════════════════════════════════════════
sales_quotation_router = APIRouter()

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
MAX_FILE_SIZE = 15 * 1024 * 1024


async def _upload_if_file(file: Optional[UploadFile]) -> Optional[str]:
    if not file:
        return None
    content = await file.read()
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large")
    url = await run_in_threadpool(upload_file, content, file.filename, file.content_type)
    return url


async def _safe_delete(url: Optional[str]):
    if url:
        try:
            await run_in_threadpool(delete_file_by_url, url)
        except Exception:
            pass


# ─── helpers to build detail response ───
def _build_detail(quotation, version):
    return {
        "id": quotation.id,
        "sq_number": quotation.sq_number,
        "customer_id": quotation.customer_id,
        "status": quotation.status.value if quotation.status else None,
        "password": quotation.password,
        "last_note_at": str(quotation.last_note_at) if quotation.last_note_at else None,
        "version": version,
    }


# ─────────────────────────────────────────
# LIST
# ─────────────────────────────────────────
@sales_quotation_router.get("/", response_model=SalesQuotationListResponse)
def list_quotations(
    search_customer: Optional[str] = None,
    search_sq_number: Optional[str] = None,
    search_date_of_delivery: Optional[str] = None,
    sort_by_total: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    items = get_all_quotations(
        db,
        search_customer=search_customer,
        search_sq_number=search_sq_number,
        search_date_of_delivery=search_date_of_delivery,
        sort_by_total=sort_by_total,
        page=page,
        page_size=page_size,
    )
    return SalesQuotationListResponse(message="Quotations fetched successfully", data=items)


# ─────────────────────────────────────────
# GET single (latest or specified version)
# ─────────────────────────────────────────
@sales_quotation_router.get("/{id}", response_model=SalesQuotationDetailResponse)
def get_quotation(
    id: int,
    version: Optional[int] = None,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    if version is not None:
        ver = get_version_by_number(db, id, version)
    else:
        ver = get_latest_version(db, id)

    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")

    return SalesQuotationDetailResponse(
        message="Quotation fetched successfully",
        data=_build_detail(quotation, ver),
    )


# ─────────────────────────────────────────
# CREATE
# ─────────────────────────────────────────
@sales_quotation_router.post("/", response_model=SalesQuotationDetailResponse)
async def create(
    data: SalesQuotationCreate,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    sq_number = get_next_sq_number(db)

    quotation = SalesQuotationModel(
        sq_number=sq_number,
        customer_id=data.customer_id,
        status=data.status or "DRAFT",
    )
    quotation = create_quotation(db, quotation)

    vd = data.version
    new_version = SalesQuotationVersionModel(
        quotation_id=quotation.id,
        version_number=1,
        is_latest_version=True,
        is_published=False,
        sales_channel_id=vd.sales_channel_id,
        date_of_delivery=vd.date_of_delivery,
        guests=vd.guests,
        po_number=vd.po_number,
        event_id=vd.event_id,
        time_of_delivery=vd.time_of_delivery,
        stand_by_time=vd.stand_by_time,
        quotation_date=vd.quotation_date,
        url1=vd.url1,
        url2=vd.url2,
        url3=vd.url3,
        url4=vd.url4,
        introductory_text=vd.introductory_text,
        name=vd.name,
        email=vd.email,
    )
    db.add(new_version)
    db.flush()

    for gd in vd.groups:
        group = SalesQuotationGroupModel(
            version_id=new_version.id,
            name=gd.name,
            sequence=gd.sequence,
        )
        db.add(group)
        db.flush()
        for item_data in gd.items:
            db.add(SalesQuotationItemsModel(
                group_id=group.id,
                sequence=item_data.sequence,
                nr=item_data.nr,
                quantity=item_data.quantity,
                price=item_data.price,
                discount=item_data.discount,
                tax=item_data.tax,
                is_child=item_data.is_child,
                article_id=item_data.article_id,
                customer_note=item_data.customer_note,
            ))

    db.commit()
    db.refresh(quotation)
    db.refresh(new_version)

    return SalesQuotationDetailResponse(
        message="Quotation created successfully",
        data=_build_detail(quotation, new_version),
    )


# ─────────────────────────────────────────
# UPDATE quotation-level
# ─────────────────────────────────────────
@sales_quotation_router.put("/{id}", response_model=SalesQuotationDetailResponse)
def update(
    id: int,
    data: SalesQuotationUpdate,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    quotation.customer_id = data.customer_id
    quotation.status = data.status
    update_quotation(db, quotation)

    ver = get_latest_version(db, id)
    return SalesQuotationDetailResponse(
        message="Quotation updated successfully",
        data=_build_detail(quotation, ver),
    )


# ─────────────────────────────────────────
# DELETE
# ─────────────────────────────────────────
@sales_quotation_router.delete("/{id}", response_model=SalesQuotationResponse)
def delete(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    quotation = delete_quotation(db, quotation)
    return SalesQuotationResponse(message="Quotation deleted successfully", data=quotation)


# ─────────────────────────────────────────
# DUPLICATE
# ─────────────────────────────────────────
@sales_quotation_router.post("/{id}/duplicate", response_model=SalesQuotationDetailResponse)
def duplicate(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    new_q = duplicate_quotation(db, quotation)
    new_q = get_quotation_by_id(db, new_q.id)
    ver = get_latest_version(db, new_q.id)

    return SalesQuotationDetailResponse(
        message="Quotation duplicated successfully",
        data=_build_detail(new_q, ver),
    )


# ─────────────────────────────────────────
# CREATE new version
# ─────────────────────────────────────────
@sales_quotation_router.post("/{id}/versions", response_model=SalesQuotationVersionResponse)
def create_new_version(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    latest = get_latest_version(db, id)
    if not latest:
        raise HTTPException(status_code=400, detail="No existing version to copy from")

    new_ver = create_version_from_source(db, id, latest)
    new_ver = get_version_by_id(db, new_ver.id)
    return SalesQuotationVersionResponse(message="Version created successfully", data=new_ver)


# ─────────────────────────────────────────
# GET specific version
# ─────────────────────────────────────────
@sales_quotation_router.get("/{id}/versions/{version_number}", response_model=SalesQuotationVersionResponse)
def get_version(
    id: int,
    version_number: int,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    ver = get_version_by_number(db, id, version_number)
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")
    return SalesQuotationVersionResponse(message="Version fetched successfully", data=ver)


# ─────────────────────────────────────────
# UPDATE version + groups + items
# ─────────────────────────────────────────
@sales_quotation_router.put("/{id}/versions/{version_id}", response_model=SalesQuotationVersionResponse)
async def update_version(
    id: int,
    version_id: int,
    data: SalesQuotationVersionUpdate,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    ver = get_version_by_id(db, version_id)
    if not ver or ver.quotation_id != id:
        raise HTTPException(status_code=404, detail="Version not found")

    # update version scalar fields
    ver.sales_channel_id = data.sales_channel_id
    ver.date_of_delivery = data.date_of_delivery
    ver.guests = data.guests
    ver.po_number = data.po_number
    ver.event_id = data.event_id
    ver.time_of_delivery = data.time_of_delivery
    ver.stand_by_time = data.stand_by_time
    ver.quotation_date = data.quotation_date
    ver.url1 = data.url1
    ver.url2 = data.url2
    ver.url3 = data.url3
    ver.url4 = data.url4
    ver.introductory_text = data.introductory_text
    ver.name = data.name
    ver.email = data.email

    # sync groups + items
    sync_groups_and_items(db, ver, data.groups)

    db.commit()
    db.refresh(ver)
    ver = get_version_by_id(db, ver.id)
    return SalesQuotationVersionResponse(message="Version updated successfully", data=ver)


# ─────────────────────────────────────────
# PUBLISH version
# ─────────────────────────────────────────
@sales_quotation_router.put("/{id}/versions/{version_id}/publish", response_model=SalesQuotationVersionResponse)
def publish_version(
    id: int,
    version_id: int,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    ver = get_version_by_id(db, version_id)
    if not ver or ver.quotation_id != id:
        raise HTTPException(status_code=404, detail="Version not found")

    # un-publish any previously published version for this quotation
    db.query(SalesQuotationVersionModel).filter(
        SalesQuotationVersionModel.quotation_id == id,
        SalesQuotationVersionModel.is_published == True,  # noqa: E712
    ).update({"is_published": False, "published_snapshot": None})

    ver.is_published = True
    ver.published_snapshot = build_version_snapshot(ver)
    db.commit()
    db.refresh(ver)

    # update quotation status
    quotation = get_quotation_by_id(db, id)
    if quotation and quotation.status and quotation.status.value == "DRAFT":
        quotation.status = "PUBLISHED"
        update_quotation(db, quotation)

    return SalesQuotationVersionResponse(message="Version published successfully", data=ver)


# ─────────────────────────────────────────
# ADD comment (admin)
# ─────────────────────────────────────────
@sales_quotation_router.post("/{id}/versions/{version_id}/comments", response_model=SalesQuotationVersionResponse)
def add_admin_comment(
    id: int,
    version_id: int,
    data: CustomerNoteCreate,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    ver = get_version_by_id(db, version_id)
    if not ver or ver.quotation_id != id:
        raise HTTPException(status_code=404, detail="Version not found")

    if data.target == "version":
        ver.customer_note = data.note
    elif data.target == "item":
        item = db.query(SalesQuotationItemsModel).filter(SalesQuotationItemsModel.id == data.target_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")
        item.customer_note = data.note
    else:
        raise HTTPException(status_code=400, detail="Invalid target, must be 'version' or 'item'")

    db.commit()
    db.refresh(ver)
    ver = get_version_by_id(db, ver.id)
    return SalesQuotationVersionResponse(message="Comment added successfully", data=ver)


# ─────────────────────────────────────────
# FILE UPLOAD for version url1-4
# ─────────────────────────────────────────
@sales_quotation_router.post("/{id}/versions/{version_id}/files", response_model=SalesQuotationVersionResponse)
async def upload_version_files(
    id: int,
    version_id: int,
    file1: Optional[UploadFile] = File(None),
    file2: Optional[UploadFile] = File(None),
    file3: Optional[UploadFile] = File(None),
    file4: Optional[UploadFile] = File(None),
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    ver = get_version_by_id(db, version_id)
    if not ver or ver.quotation_id != id:
        raise HTTPException(status_code=404, detail="Version not found")

    files = [file1, file2, file3, file4]
    current_urls = [ver.url1, ver.url2, ver.url3, ver.url4]
    new_urls = []

    for f, old_url in zip(files, current_urls):
        if f:
            new_url = await _upload_if_file(f)
            await _safe_delete(old_url)
            new_urls.append(new_url)
        else:
            new_urls.append(old_url)

    ver.url1, ver.url2, ver.url3, ver.url4 = new_urls
    db.commit()
    db.refresh(ver)
    ver = get_version_by_id(db, ver.id)
    return SalesQuotationVersionResponse(message="Files uploaded successfully", data=ver)


# ═══════════════════════════════════════════
# Customer router (unauthenticated)
# ═══════════════════════════════════════════
sales_quotation_customer_router = APIRouter()


# ─────────────────────────────────────────
# LOOKUP (before password)
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/customer/lookup", response_model=CustomerLookupDataResponse)
def customer_lookup(
    data: CustomerLookupRequest,
    db: Session = Depends(get_db),
):
    quotation = lookup_quotation_for_customer(db, data.event_name, data.customer_name)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    return CustomerLookupDataResponse(
        message="Quotation found",
        data=CustomerLookupResponse(quotation_id=quotation.id),
    )


# ─────────────────────────────────────────
# ACCESS with password
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/customer/{id}/access", response_model=SalesQuotationDetailResponse)
def customer_access(
    id: int,
    data: CustomerPasswordRequest,
    db: Session = Depends(get_db),
):
    quotation = verify_quotation_password(db, id, data.password)
    if not quotation:
        raise HTTPException(status_code=403, detail="Invalid password")

    ver = get_published_version(db, id)
    if not ver:
        ver = get_latest_version(db, id)

    return SalesQuotationDetailResponse(
        message="Access granted",
        data=_build_detail(quotation, ver),
    )


# ─────────────────────────────────────────
# GET published version (or specific)
# ─────────────────────────────────────────
@sales_quotation_customer_router.get("/customer/{id}", response_model=SalesQuotationDetailResponse)
def customer_get_quotation(
    id: int,
    version: Optional[int] = None,
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    if version is not None:
        ver = get_version_by_number(db, id, version)
    else:
        ver = get_published_version(db, id)
        if not ver:
            ver = get_latest_version(db, id)

    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")

    return SalesQuotationDetailResponse(
        message="Quotation fetched successfully",
        data=_build_detail(quotation, ver),
    )


# ─────────────────────────────────────────
# UPDATE pickup (customer only)
# ─────────────────────────────────────────
@sales_quotation_customer_router.put("/customer/{id}/pickup", response_model=SalesQuotationVersionResponse)
def customer_update_pickup(
    id: int,
    data: CustomerPickupUpdate,
    db: Session = Depends(get_db),
):
    ver = get_published_version(db, id)
    if not ver:
        ver = get_latest_version(db, id)
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")

    ver.pickup = data.pickup
    ver.pickup_date = data.pickup_date
    ver.pickup_time = data.pickup_time

    db.commit()
    db.refresh(ver)
    return SalesQuotationVersionResponse(message="Pickup updated successfully", data=ver)


# ─────────────────────────────────────────
# ADD comment (customer)
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/customer/{id}/comments", response_model=SalesQuotationVersionResponse)
def customer_add_comment(
    id: int,
    data: CustomerNoteCreate,
    db: Session = Depends(get_db),
):
    ver = get_published_version(db, id)
    if not ver:
        ver = get_latest_version(db, id)
    if not ver:
        raise HTTPException(status_code=404, detail="Version not found")

    if data.target == "version":
        ver.customer_note = data.note
        ver.has_new_customer_note = True
    elif data.target == "item":
        item = db.query(SalesQuotationItemsModel).filter(SalesQuotationItemsModel.id == data.target_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")
        item.customer_note = data.note
        ver.has_new_customer_note = True
    else:
        raise HTTPException(status_code=400, detail="Invalid target")

    # update last_note_at on the parent quotation
    quotation = get_quotation_by_id(db, id)
    if quotation:
        quotation.last_note_at = datetime.utcnow()

    db.commit()
    db.refresh(ver)
    ver = get_version_by_id(db, ver.id)
    return SalesQuotationVersionResponse(message="Comment added successfully", data=ver)
