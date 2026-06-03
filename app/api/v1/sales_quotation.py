import hmac
import logging
from datetime import datetime, date
from types import SimpleNamespace
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header, UploadFile, File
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
from app.core.enum import QuotationStatus
from app.schemas.sales_quotation import (
    SalesQuotationCreate,
    SalesQuotationUpdate,
    SalesQuotationResponse,
    SalesQuotationDetailResponse,
    SalesQuotationListResponse,
    SalesQuotationVersionUpdate,
    SalesQuotationVersionResponse,
    CustomerLookupRequest,
    CustomerLookupDataResponse,
    CustomerLookupResponse,
    CustomerPasswordRequest,
    CustomerPickupUpdate,
    CustomerNoteCreate,
    ItemNoteUpdate,
    ItemNoteUpdateResponse,
    SalesQuotationCustomerSummaryResponse,
    SalesQuotationCustomerSummary,
    CustomerShippingAddress,
)
from app.crud.sales_quotation import (
    get_next_sq_number,
    get_quotation_by_id,
    get_quotation_by_sq_number,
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
    build_version_snapshot,
)

logger = logging.getLogger(__name__)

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
    url = await run_in_threadpool(upload_file, content, file.filename, file.content_type, "quotations")
    return url


async def _safe_delete(url: Optional[str]):
    if url:
        try:
            await run_in_threadpool(delete_file_by_url, url)
        except Exception as e:
            logger.warning("Failed to delete file from Firebase: %s — %s", url, e)


# ─── helpers to build detail response ───
def _build_detail(quotation, version):
    customer_address = None
    if version and version.address:
        a = version.address
        customer_address = {
            "billing_street": a.billing_street,
            "billing_zip_code": a.billing_zip_code,
            "billing_city": a.billing_city,
            "billing_country": a.billing_country,
            "billing_email": a.billing_email,
            "shipping_street": a.shipping_street,
            "shipping_zip_code": a.shipping_zip_code,
            "shipping_city": a.shipping_city,
            "shipping_country": a.shipping_country,
        }

    customer_contact = None
    if version and version.contact:
        c = version.contact
        customer_contact = {
            "id": c.id,
            "primary_first_name": c.primary_first_name,
            "primary_last_name": c.primary_last_name,
            "primary_email": c.primary_email,
            "primary_phone": c.primary_phone,
            "billing_first_name": c.billing_first_name,
            "billing_last_name": c.billing_last_name,
            "billing_email": c.billing_email,
            "billing_phone": c.billing_phone,
        }

    return {
        "id": quotation.id,
        "is_accepted": quotation.is_accepted,
        "sq_number": quotation.sq_number,
        "customer_id": quotation.customer_id,
        "company": quotation.customer.company if quotation.customer else None,
        "status": quotation.status.value if quotation.status else None,
        "password": quotation.password,
        "last_note_at": str(quotation.last_note_at) if quotation.last_note_at else None,
        "version": version,
        "customer_address": customer_address,
        "customer_contact": customer_contact,
        "created_by_name": (
            f"{quotation.created_by.first_name} {quotation.created_by.last_name}"
            if quotation.created_by else None
        ),
    }


def _snapshot_version(ver):
    """Return a SimpleNamespace that presents published_snapshot scalar fields to the customer.

    Admin-owned fields (header, groups, items) come from the frozen snapshot so that
    in-progress edits to the live version are invisible until a new publish.
    Customer-mutable fields (pickup, notes) and ORM relationships always reflect live state.
    """
    snap = ver.published_snapshot or {}

    def _to_date(val):
        if val is None or isinstance(val, date):
            return val
        try:
            return date.fromisoformat(str(val))
        except (ValueError, TypeError):
            return None

    return SimpleNamespace(
        id=ver.id,
        version_number=snap.get("version_number", ver.version_number),
        is_latest_version=ver.is_latest_version,
        is_published=ver.is_published,
        quotation_id=ver.quotation_id,
        sales_channel_id=snap.get("sales_channel_id", ver.sales_channel_id),
        date_of_delivery=_to_date(snap.get("date_of_delivery")) if "date_of_delivery" in snap else ver.date_of_delivery,
        guests=snap.get("guests", ver.guests),
        po_number=snap.get("po_number", ver.po_number),
        event_id=snap.get("event_id", ver.event_id),
        time_of_delivery=snap.get("time_of_delivery", ver.time_of_delivery),
        stand_by_time=snap.get("stand_by_time", ver.stand_by_time),
        quotation_date=_to_date(snap.get("quotation_date")) if "quotation_date" in snap else ver.quotation_date,
        url1=snap.get("url1", ver.url1),
        url2=snap.get("url2", ver.url2),
        url3=snap.get("url3", ver.url3),
        url4=snap.get("url4", ver.url4),
        introductory_text=snap.get("introductory_text", ver.introductory_text),
        name=snap.get("name", ver.name),
        email=snap.get("email", ver.email),
        address_id=snap.get("address_id", ver.address_id),
        contact_id=snap.get("contact_id", ver.contact_id),
        # Customer-mutable live fields
        customer_note=ver.customer_note,
        has_new_customer_note=ver.has_new_customer_note,
        published_snapshot=ver.published_snapshot,
        pickup=ver.pickup,
        pickup_date=ver.pickup_date,
        pickup_time=ver.pickup_time,
        # Live ORM relationships (published version's groups are frozen in normal workflow)
        groups=ver.groups,
        address=ver.address,
        contact=ver.contact,
        event=ver.event,
    )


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
    items, total_count = get_all_quotations(
        db,
        search_customer=search_customer,
        search_sq_number=search_sq_number,
        search_date_of_delivery=search_date_of_delivery,
        sort_by_total=sort_by_total,
        page=page,
        page_size=page_size,
    )
    return SalesQuotationListResponse(
        message="Quotations fetched successfully",
        data=items,
        total_count=total_count,
    )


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
        created_by_id=current_user.id,
    )
    quotation = create_quotation(db, quotation)

    vd = data.version

    # Auto-select first address and contact from customer when caller doesn't supply one
    from app.models.address import Address as AddressModel
    from app.models.contact import Contact as ContactModel
    auto_address_id = None
    auto_contact_id = None
    if data.customer_id:
        first_addr = (
            db.query(AddressModel)
            .filter(AddressModel.customer_id == data.customer_id)
            .order_by(AddressModel.sequence)
            .first()
        )
        first_contact = (
            db.query(ContactModel)
            .filter(ContactModel.customer_id == data.customer_id)
            .order_by(ContactModel.sequence)
            .first()
        )
        auto_address_id = first_addr.id if first_addr else None
        auto_contact_id = first_contact.id if first_contact else None

    # ── Template path ──────────────────────────────────────────────────────────
    if data.sales_quotation_template_id:
        from app.models.sales_quotation_template import SalesQuotationTemplate
        tmpl = db.query(SalesQuotationTemplate).filter(
            SalesQuotationTemplate.id == data.sales_quotation_template_id
        ).first()
        if not tmpl:
            raise HTTPException(status_code=404, detail="Template not found")

        def _pick(request_val, template_val):
            # Template value takes priority; request body is used only if template field is None
            return template_val if template_val is not None else request_val

        new_version = SalesQuotationVersionModel(
            quotation_id=quotation.id,
            version_number=1,
            is_latest_version=True,
            is_published=False,
            sales_channel_id=_pick(vd.sales_channel_id if vd else None, tmpl.sales_channel_id),
            date_of_delivery=_pick(vd.date_of_delivery if vd else None, tmpl.date_of_delivery),
            guests=_pick(vd.guests if vd else None, tmpl.guests),
            po_number=_pick(vd.po_number if vd else None, tmpl.po_number),
            event_id=_pick(vd.event_id if vd else None, tmpl.event_id),
            time_of_delivery=_pick(vd.time_of_delivery if vd else None, tmpl.time_of_delivery),
            stand_by_time=_pick(vd.stand_by_time if vd else None, tmpl.stand_by_time),
            quotation_date=_pick(vd.quotation_date if vd else None, tmpl.quotation_date),
            url1=_pick(vd.url1 if vd else None, tmpl.url1),
            url2=_pick(vd.url2 if vd else None, tmpl.url2),
            url3=_pick(vd.url3 if vd else None, tmpl.url3),
            url4=_pick(vd.url4 if vd else None, tmpl.url4),
            introductory_text=_pick(vd.introductory_text if vd else None, tmpl.introductory_text),
            name=_pick(vd.name if vd else None, tmpl.contact_name),
            email=_pick(vd.email if vd else None, tmpl.email),
            address_id=(vd.address_id if vd else None) or auto_address_id,
            contact_id=(vd.contact_id if vd else None) or auto_contact_id,
        )
        db.add(new_version)
        db.flush()

        for tg in sorted(tmpl.groups, key=lambda g: g.sequence):
            group = SalesQuotationGroupModel(
                version_id=new_version.id,
                name=tg.name,
                sequence=tg.sequence,
            )
            db.add(group)
            db.flush()
            for ti in sorted(tg.items, key=lambda i: i.sequence):
                db.add(SalesQuotationItemsModel(
                    group_id=group.id,
                    sequence=ti.sequence,
                    nr=ti.nr,
                    quantity=ti.quantity,
                    price=ti.price,
                    discount=ti.discount,
                    tax=ti.tax,
                    is_child=ti.is_child,
                    article_id=ti.article_id,
                ))

    # ── Standard path ──────────────────────────────────────────────────────────
    else:
        if not vd:
            raise HTTPException(status_code=422, detail="version is required when no template is provided")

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
            address_id=vd.address_id or auto_address_id,
            contact_id=vd.contact_id or auto_contact_id,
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
    quotation.is_accepted = data.is_accepted
    update_quotation(db, quotation)
    db.commit()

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
    db.commit()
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
    db.commit()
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
    ver.address_id = data.address_id
    ver.contact_id = data.contact_id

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
    if quotation and quotation.status == QuotationStatus.DRAFT:
        quotation.status = QuotationStatus.PUBLISHED
        update_quotation(db, quotation)
        db.commit()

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
# PATCH item customer_note (admin)
# PATCH /{id}/items/{item_id}/customer-note
# ─────────────────────────────────────────
@sales_quotation_router.patch("/{id}/items/{item_id}/customer-note", response_model=ItemNoteUpdateResponse)
def patch_item_customer_note_admin(
    id: int,
    item_id: int,
    data: ItemNoteUpdate,
    current_user: User = Depends(RequireAccess("/dashboard/quotations")),
    db: Session = Depends(get_db),
):
    """Update the customer_note of a specific sales_quotation_item by its id.
    The quotation id (`id`) is used only to verify ownership."""
    # Verify quotation exists
    quotation = get_quotation_by_id(db, id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    item = db.query(SalesQuotationItemsModel).filter(SalesQuotationItemsModel.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.customer_note = data.note
    db.commit()
    db.refresh(item)
    return ItemNoteUpdateResponse(message="Item customer note updated successfully", data=item)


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
# CUSTOMER SUMMARY — single by sq_number
# GET /quotations/customer/{sq_number}/summary
# ─────────────────────────────────────────
@sales_quotation_customer_router.get("/{sq_number:path}/summary", response_model=SalesQuotationCustomerSummaryResponse)
def get_customer_summary_by_sq_number(
    sq_number: str,
    db: Session = Depends(get_db),
):
    from app.models.customer import Customer
    from app.models.address import Address

    q = (
        db.query(SalesQuotationModel)
        .filter(SalesQuotationModel.sq_number == sq_number)
        .first()
    )

    if not q:
        return SalesQuotationCustomerSummaryResponse(message="Quotation not found", data=[])

    shipping_addr = None
    if q.customer:
        first_addr = (
            db.query(Address)
            .filter(
                Address.customer_id == q.customer_id,
                Address.shipping_street.isnot(None),
            )
            .order_by(Address.sequence)
            .first()
        )
        if first_addr:
            shipping_addr = CustomerShippingAddress(
                shipping_street=first_addr.shipping_street,
                shipping_zip_code=first_addr.shipping_zip_code,
                shipping_city=first_addr.shipping_city,
                shipping_country=first_addr.shipping_country,
            )

    created_by_name = None
    if q.created_by:
        created_by_name = f"{q.created_by.first_name} {q.created_by.last_name}".strip()

    summary = SalesQuotationCustomerSummary(
        id=q.id,
        sq_number=q.sq_number,
        customer_name=q.customer.company if q.customer else None,
        shipping_address=shipping_addr,
        created_by_name=created_by_name,
        is_accepted=q.is_accepted,
    )
    return SalesQuotationCustomerSummaryResponse(message="Quotation fetched successfully", data=[summary])


# ─────────────────────────────────────────
# LOOKUP (before password)
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/lookup", response_model=CustomerLookupDataResponse)
def customer_lookup(
    data: CustomerLookupRequest,
    db: Session = Depends(get_db),
):
    quotation = lookup_quotation_for_customer(db, data.event_name, data.customer_name)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    return CustomerLookupDataResponse(
        message="Quotation found",
        data=CustomerLookupResponse(quotation_id=quotation.id, sq_number=quotation.sq_number),
    )


# ─────────────────────────────────────────
# ACCESS with password
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/{sq_number:path}/access", response_model=SalesQuotationDetailResponse)
def customer_access(
    sq_number: str,
    data: CustomerPasswordRequest,
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_sq_number(db, sq_number)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    if not hmac.compare_digest(quotation.password or "", data.password or ""):
        raise HTTPException(status_code=403, detail="Invalid password")

    ver = get_published_version(db, quotation.id)
    if not ver:
        raise HTTPException(status_code=404, detail="Quotation not published")

    display_ver = _snapshot_version(ver) if ver.published_snapshot else ver
    detail = _build_detail(quotation, display_ver)

    # Fall back to event URLs if version-specific URLs are not set
    version_obj = detail["version"]
    if version_obj:
        event_obj = getattr(version_obj, "event", None)
        if not version_obj.url1:
            version_obj.url1 = event_obj.url1 if event_obj else None
        if not version_obj.url2:
            version_obj.url2 = event_obj.url2 if event_obj else None
        if not version_obj.url3:
            version_obj.url3 = event_obj.url3 if event_obj else None
        if not version_obj.url4:
            version_obj.url4 = event_obj.url4 if event_obj else None

    return SalesQuotationDetailResponse(
        message="Access granted",
        data=detail,
    )


# ─────────────────────────────────────────
# ACCEPT quotation (customer)
# PUT /customer/{sq_number}/accept
# ─────────────────────────────────────────
@sales_quotation_customer_router.put("/{sq_number:path}/accept", response_model=SalesQuotationDetailResponse)
def customer_accept_quotation(
    sq_number: str,
    x_quotation_password: str = Header(..., alias="x-quotation-password"),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_sq_number(db, sq_number)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    if not hmac.compare_digest(quotation.password or "", x_quotation_password or ""):
        raise HTTPException(status_code=403, detail="Invalid password")

    ver = get_published_version(db, quotation.id)
    if not ver:
        raise HTTPException(status_code=404, detail="Quotation not published")

    quotation.is_accepted = True
    quotation.status = QuotationStatus.ACCEPTED
    db.commit()
    db.refresh(quotation)

    display_ver = _snapshot_version(ver) if ver.published_snapshot else ver
    return SalesQuotationDetailResponse(
        message="Quotation accepted successfully",
        data=_build_detail(quotation, display_ver),
    )


# ─────────────────────────────────────────
# GET published version (or specific)
# ─────────────────────────────────────────
@sales_quotation_customer_router.get("/{sq_number:path}", response_model=SalesQuotationDetailResponse)
def customer_get_quotation(
    sq_number: str,
    version: Optional[int] = None,
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_sq_number(db, sq_number)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    if version is not None:
        ver = get_version_by_number(db, quotation.id, version)
        if not ver or not ver.is_published:
            raise HTTPException(status_code=404, detail="Version not found or not published")
    else:
        ver = get_published_version(db, quotation.id)
        if not ver:
            raise HTTPException(status_code=404, detail="Quotation not published")

    display_ver = _snapshot_version(ver) if ver.published_snapshot else ver
    return SalesQuotationDetailResponse(
        message="Quotation fetched successfully",
        data=_build_detail(quotation, display_ver),
    )


# ─────────────────────────────────────────
# UPDATE pickup (customer only)
# ─────────────────────────────────────────
@sales_quotation_customer_router.put("/{sq_number:path}/pickup", response_model=SalesQuotationVersionResponse)
def customer_update_pickup(
    sq_number: str,
    data: CustomerPickupUpdate,
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_sq_number(db, sq_number)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    ver = get_published_version(db, quotation.id)
    if not ver:
        raise HTTPException(status_code=404, detail="Quotation not published")

    ver.pickup = data.pickup
    ver.pickup_date = data.pickup_date
    ver.pickup_time = data.pickup_time

    db.commit()
    db.refresh(ver)
    return SalesQuotationVersionResponse(message="Pickup updated successfully", data=ver)


# ─────────────────────────────────────────
# ADD comment (customer)
# ─────────────────────────────────────────
@sales_quotation_customer_router.post("/{sq_number:path}/comments", response_model=SalesQuotationVersionResponse)
def customer_add_comment(
    sq_number: str,
    data: CustomerNoteCreate,
    x_quotation_password: str = Header(..., alias="x-quotation-password"),
    db: Session = Depends(get_db),
):
    quotation = get_quotation_by_sq_number(db, sq_number)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    if not hmac.compare_digest(quotation.password or "", x_quotation_password or ""):
        raise HTTPException(status_code=403, detail="Invalid password")

    ver = get_published_version(db, quotation.id)
    if not ver:
        raise HTTPException(status_code=404, detail="Quotation not published")

    if data.target == "version":
        ver.customer_note = data.note
        ver.has_new_customer_note = True
    elif data.target == "item":
        published_item_ids = {i.id for g in ver.groups for i in g.items}
        if data.target_id not in published_item_ids:
            raise HTTPException(status_code=404, detail="Item not found in published version")
        item = db.query(SalesQuotationItemsModel).filter(SalesQuotationItemsModel.id == data.target_id).first()
        item.customer_note = data.note
        ver.has_new_customer_note = True
    else:
        raise HTTPException(status_code=400, detail="Invalid target")

    # update last_note_at on the parent quotation
    quotation.last_note_at = datetime.utcnow()

    db.commit()
    db.refresh(ver)
    ver = get_version_by_id(db, ver.id)
    return SalesQuotationVersionResponse(message="Comment added successfully", data=ver)


# ─────────────────────────────────────────
# PATCH item customer_note (customer)
# PATCH /customer/{sq_number_or_id}/items/{item_id}/customer-note
# ─────────────────────────────────────────
@sales_quotation_customer_router.patch("/{sq_number_or_id}/items/{item_id}/customer-note", response_model=ItemNoteUpdateResponse)
def customer_patch_item_customer_note(
    sq_number_or_id: str,
    item_id: int,
    data: ItemNoteUpdate,
    x_quotation_password: str = Header(..., alias="x-quotation-password"),
    db: Session = Depends(get_db),
):
    quotation = None
    if sq_number_or_id.isdigit():
        quotation = get_quotation_by_id(db, int(sq_number_or_id))
    if not quotation:
        quotation = get_quotation_by_sq_number(db, sq_number_or_id)
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    if not hmac.compare_digest(quotation.password or "", x_quotation_password or ""):
        raise HTTPException(status_code=403, detail="Invalid password")

    ver = get_published_version(db, quotation.id)
    if not ver:
        raise HTTPException(status_code=404, detail="Quotation not published")

    published_item_ids = {i.id for g in ver.groups for i in g.items}
    if item_id not in published_item_ids:
        raise HTTPException(status_code=404, detail="Item not found in published version")

    item = db.query(SalesQuotationItemsModel).filter(SalesQuotationItemsModel.id == item_id).first()
    item.customer_note = data.note

    quotation.last_note_at = datetime.utcnow()
    ver.has_new_customer_note = True

    db.commit()
    db.refresh(item)
    return ItemNoteUpdateResponse(message="Item customer note updated successfully", data=item)
