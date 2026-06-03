from datetime import datetime
from typing import Optional
from sqlalchemy import func, case, desc, asc
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.sales_quotation import SalesQuotation
from app.models.sales_quotation_version import SalesQuotationVersion
from app.models.sales_quotation_group import SalesQuotationGroup
from app.models.sales_quotation_items import SalesQuotationItems
from app.models.customer import Customer
from app.models.user import User
from app.models.events import Event
from app.models.number_range import NumberRange
from app.core.enum import NumberRangeType


# ───────────────────────────────────────────
# SQ Number  (uses NumberRange + row-level lock)
# ───────────────────────────────────────────
def get_next_sq_number(db: Session) -> str:
    """
    Atomically allocate the next SQ number from the NumberRange table.

    Strategy
    --------
    * SELECT … FOR UPDATE locks the NumberRange row for the duration of the
      caller's transaction, preventing concurrent requests from reading the
      same counter value.
    * `current_number` stores the last-used numeric value (as a string).
    * If no NumberRange exists for QUOTATIONS, we fall back to counting
      existing quotations so the sequence stays consistent.
    * The caller is responsible for committing (or rolling back) the
      transaction; flushing here is enough to keep the increment visible
      inside the same transaction.
    """
    nr = (
        db.query(NumberRange)
        .filter(NumberRange.name == NumberRangeType.QUOTATIONS)
        .with_for_update()          # row-level lock – blocks concurrent callers
        .first()
    )

    if nr is None:
        # Fallback: derive number from existing quotations
        count = db.query(func.count(SalesQuotation.id)).scalar() or 0
        num = count + 1
        prefix = "SQ"
    else:
        # Determine starting point
        if nr.current_number:
            try:
                num = int(nr.current_number) + 1
            except ValueError:
                num = int(nr.start_number or "1")
        else:
            num = int(nr.start_number or "1")

        prefix = (nr.prefix or "SQ").rstrip("/")

        # Persist the new counter value within the ongoing transaction
        nr.current_number = str(num)
        db.flush()

    return f"{prefix}/{num:05d}"


# ───────────────────────────────────────────
# Basic CRUD
# ───────────────────────────────────────────
def get_quotation_by_id(db: Session, id: int) -> SalesQuotation:
    return (
        db.query(SalesQuotation)
        .options(
            joinedload(SalesQuotation.versions)
            .joinedload(SalesQuotationVersion.groups)
            .joinedload(SalesQuotationGroup.items)
            .joinedload(SalesQuotationItems.article),
            joinedload(SalesQuotation.customer).selectinload(Customer.addresses),
            joinedload(SalesQuotation.customer).selectinload(Customer.contacts),
            joinedload(SalesQuotation.created_by),
        )
        .filter(SalesQuotation.id == id)
        .first()
    )


def get_quotation_by_sq_number(db: Session, sq_number: str) -> SalesQuotation:
    """Eager-load customer and created_by to prevent lazy SELECT per attribute access."""
    return (
        db.query(SalesQuotation)
        .options(
            joinedload(SalesQuotation.customer),
            joinedload(SalesQuotation.created_by),
        )
        .filter(SalesQuotation.sq_number == sq_number)
        .first()
    )


def create_quotation(db: Session, quotation: SalesQuotation) -> SalesQuotation:
    """Add quotation to session and flush to obtain its auto-generated ID.
    Caller owns the transaction boundary (commit)."""
    db.add(quotation)
    db.flush()
    return quotation


def update_quotation(db: Session, quotation: SalesQuotation) -> SalesQuotation:
    """Flush pending changes; caller is responsible for committing."""
    db.flush()
    return quotation


def delete_quotation(db: Session, quotation: SalesQuotation) -> SalesQuotation:
    db.delete(quotation)
    db.commit()
    return quotation


# ───────────────────────────────────────────
# List with search / sort / comments-first
# ───────────────────────────────────────────
def get_all_quotations(
    db: Session,
    search_customer: Optional[str] = None,
    search_sq_number: Optional[str] = None,
    search_date_of_delivery: Optional[str] = None,
    sort_by_total: Optional[str] = None,  # "asc" | "desc"
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[dict], int]:
    """
    Returns lightweight list dicts ready for the SalesQuotationListItem schema.
    Default ordering: quotations with unread comments first, then by created_at desc.
    """
    # sub-query: latest version per quotation
    latest_version_sq = (
        db.query(
            SalesQuotationVersion.quotation_id,
            func.max(SalesQuotationVersion.version_number).label("max_ver"),
        )
        .group_by(SalesQuotationVersion.quotation_id)
        .subquery()
    )

    latest_version = (
        db.query(SalesQuotationVersion)
        .join(
            latest_version_sq,
            (SalesQuotationVersion.quotation_id == latest_version_sq.c.quotation_id)
            & (SalesQuotationVersion.version_number == latest_version_sq.c.max_ver),
        )
        .subquery()
    )

    # sub-query: total amount per version
    total_amount_sq = (
        db.query(
            SalesQuotationGroup.version_id,
            func.coalesce(
                func.sum(
                    SalesQuotationItems.quantity
                    * SalesQuotationItems.price
                    * (1 - SalesQuotationItems.discount / 100)
                    * (1 + SalesQuotationItems.tax / 100)
                ),
                0,
            ).label("total_amount"),
        )
        .join(SalesQuotationItems, SalesQuotationItems.group_id == SalesQuotationGroup.id)
        .group_by(SalesQuotationGroup.version_id)
        .subquery()
    )

    query = (
        db.query(
            SalesQuotation.id,
            SalesQuotation.is_accepted,
            SalesQuotation.sq_number,
            SalesQuotation.status,
            SalesQuotation.last_note_at,
            Customer.company.label("customer_name"),
            latest_version.c.date_of_delivery,
            latest_version.c.has_new_customer_note,
            func.coalesce(total_amount_sq.c.total_amount, 0).label("total_amount"),
            (User.first_name + " " + User.last_name).label("created_by_name"),
        )
        .outerjoin(Customer, SalesQuotation.customer_id == Customer.id)
        .outerjoin(User, SalesQuotation.created_by_id == User.id)
        .outerjoin(latest_version, SalesQuotation.id == latest_version.c.quotation_id)
        .outerjoin(total_amount_sq, latest_version.c.id == total_amount_sq.c.version_id)
    )

    # ── filters ──
    if search_customer:
        query = query.filter(Customer.company.ilike(f"%{search_customer}%"))
    if search_sq_number:
        query = query.filter(SalesQuotation.sq_number.ilike(f"%{search_sq_number}%"))
    if search_date_of_delivery:
        query = query.filter(latest_version.c.date_of_delivery == search_date_of_delivery)

    # ── ordering ──
    if sort_by_total == "asc":
        query = query.order_by(asc("total_amount"))
    elif sort_by_total == "desc":
        query = query.order_by(desc("total_amount"))
    else:
        # default: unread comments first, then newest
        query = query.order_by(
            desc(
                case(
                    (latest_version.c.has_new_customer_note == True, 1),  # noqa
                    else_=0,
                )
            ),
            case(
                (SalesQuotation.last_note_at == None, 1),
                else_=0,
            ),
            SalesQuotation.last_note_at.desc(),
            SalesQuotation.id.desc(),
        )

    windowed_query = query.add_columns(func.count().over().label("total_count"))
    rows = windowed_query.offset((page - 1) * page_size).limit(page_size).all()

    total_count = rows[0].total_count if rows else 0
    results = []
    for r in rows:
        results.append(
            {
                "id": r.id,
                "is_accepted": r.is_accepted,
                "sq_number": r.sq_number,
                "customer_name": r.customer_name,
                "status": r.status.value if r.status else None,
                "date_of_delivery": r.date_of_delivery,
                "total_amount": round(float(r.total_amount), 2),
                "has_unread_comments": bool(r.has_new_customer_note),
                "created_by_name": r.created_by_name,
            }
        )
    return results, total_count


# ───────────────────────────────────────────
# Version helpers
# ───────────────────────────────────────────
def get_version_by_id(db: Session, version_id: int) -> SalesQuotationVersion:
    return (
        db.query(SalesQuotationVersion)
        .options(
            joinedload(SalesQuotationVersion.groups)
            .joinedload(SalesQuotationGroup.items)
            .joinedload(SalesQuotationItems.article),
            joinedload(SalesQuotationVersion.contact),
        )
        .filter(SalesQuotationVersion.id == version_id)
        .first()
    )


def get_version_by_number(db: Session, quotation_id: int, version_number: int) -> SalesQuotationVersion:
    return (
        db.query(SalesQuotationVersion)
        .options(
            joinedload(SalesQuotationVersion.groups)
            .joinedload(SalesQuotationGroup.items)
            .joinedload(SalesQuotationItems.article),
            joinedload(SalesQuotationVersion.contact),
        )
        .filter(
            SalesQuotationVersion.quotation_id == quotation_id,
            SalesQuotationVersion.version_number == version_number,
        )
        .first()
    )


def get_latest_version(db: Session, quotation_id: int) -> SalesQuotationVersion:
    return (
        db.query(SalesQuotationVersion)
        .options(
            joinedload(SalesQuotationVersion.groups)
            .joinedload(SalesQuotationGroup.items)
            .joinedload(SalesQuotationItems.article),
            joinedload(SalesQuotationVersion.event),
            joinedload(SalesQuotationVersion.contact),
        )
        .filter(
            SalesQuotationVersion.quotation_id == quotation_id,
            SalesQuotationVersion.is_latest_version == True,  # noqa: E712
        )
        .first()
    )


def get_published_version(db: Session, quotation_id: int) -> SalesQuotationVersion:
    return (
        db.query(SalesQuotationVersion)
        .options(
            joinedload(SalesQuotationVersion.groups)
            .joinedload(SalesQuotationGroup.items)
            .joinedload(SalesQuotationItems.article),
            joinedload(SalesQuotationVersion.contact),
        )
        .filter(
            SalesQuotationVersion.quotation_id == quotation_id,
            SalesQuotationVersion.is_published == True,  # noqa: E712
        )
        .first()
    )


def create_version_from_source(db: Session, quotation_id: int, source_version: SalesQuotationVersion) -> SalesQuotationVersion:
    """
    Creates a new version copying all values from source but stripping comments.
    Sets old latest to is_latest_version=False.
    """
    # un-flag current latest
    db.query(SalesQuotationVersion).filter(
        SalesQuotationVersion.quotation_id == quotation_id,
        SalesQuotationVersion.is_latest_version == True,  # noqa: E712
    ).update({"is_latest_version": False})

    new_version = SalesQuotationVersion(
        quotation_id=quotation_id,
        version_number=source_version.version_number + 1,
        is_latest_version=True,
        is_published=False,
        sales_channel_id=source_version.sales_channel_id,
        date_of_delivery=source_version.date_of_delivery,
        guests=source_version.guests,
        po_number=source_version.po_number,
        event_id=source_version.event_id,
        time_of_delivery=source_version.time_of_delivery,
        stand_by_time=source_version.stand_by_time,
        quotation_date=source_version.quotation_date,
        url1=source_version.url1,
        url2=source_version.url2,
        url3=source_version.url3,
        url4=source_version.url4,
        introductory_text=source_version.introductory_text,
        name=source_version.name,
        email=source_version.email,
        # comments stripped
        customer_note=None,
        has_new_customer_note=False,
        pickup=source_version.pickup,
        pickup_date=source_version.pickup_date,
        pickup_time=source_version.pickup_time,
        address_id=source_version.address_id,
        contact_id=source_version.contact_id,
    )
    db.add(new_version)
    db.flush()

    # copy groups + items (without comments)
    created_groups = []
    for group in source_version.groups:
        new_group = SalesQuotationGroup(
            version_id=new_version.id,
            name=group.name,
            sequence=group.sequence,
        )
        db.add(new_group)
        created_groups.append((group, new_group))

    # Flush once after all groups so their IDs are populated before adding items
    db.flush()

    for source_group, new_group in created_groups:
        for item in source_group.items:
            new_item = SalesQuotationItems(
                group_id=new_group.id,
                sequence=item.sequence,
                nr=item.nr,
                quantity=item.quantity,
                price=item.price,
                discount=item.discount,
                tax=item.tax,
                is_child=item.is_child,
                article_id=item.article_id,
                customer_note=None,  # stripped
            )
            db.add(new_item)

    return new_version


# ───────────────────────────────────────────
# Sync groups + items (update-in-place)
# ───────────────────────────────────────────
def sync_groups_and_items(db: Session, version: SalesQuotationVersion, groups_data: list):
    """
    Replaces the version's groups/items with the incoming data.
    Existing groups/items not in the payload are deleted (cascade).
    """
    existing_groups = {g.id: g for g in version.groups}
    incoming_group_ids = set()

    for gd in groups_data:
        group_id = getattr(gd, "id", None)
        if group_id and group_id in existing_groups:
            # update existing group
            g = existing_groups[group_id]
            g.name = gd.name
            g.sequence = gd.sequence
            incoming_group_ids.add(group_id)
        else:
            # new group
            g = SalesQuotationGroup(
                version_id=version.id,
                name=gd.name,
                sequence=gd.sequence,
            )
            db.add(g)
            db.flush()

        # sync items within this group
        existing_items = {i.id: i for i in g.items} if group_id and group_id in existing_groups else {}
        incoming_item_ids = set()

        for item_data in gd.items:
            item_id = getattr(item_data, "id", None)
            if item_id and item_id in existing_items:
                item = existing_items[item_id]
                item.sequence = item_data.sequence
                item.nr = item_data.nr
                item.quantity = item_data.quantity
                item.price = item_data.price
                item.discount = item_data.discount
                item.tax = item_data.tax
                item.is_child = item_data.is_child
                item.article_id = item_data.article_id
                item.customer_note = item_data.customer_note
                incoming_item_ids.add(item_id)
            else:
                new_item = SalesQuotationItems(
                    group_id=g.id,
                    sequence=item_data.sequence,
                    nr=item_data.nr,
                    quantity=item_data.quantity,
                    price=item_data.price,
                    discount=item_data.discount,
                    tax=item_data.tax,
                    is_child=item_data.is_child,
                    article_id=item_data.article_id,
                    customer_note=item_data.customer_note,
                )
                db.add(new_item)

        # delete removed items
        for iid, item in existing_items.items():
            if iid not in incoming_item_ids:
                db.delete(item)

    # delete removed groups
    for gid, group in existing_groups.items():
        if gid not in incoming_group_ids:
            db.delete(group)

    db.flush()


# ───────────────────────────────────────────
# Duplicate
# ───────────────────────────────────────────
def duplicate_quotation(db: Session, source: SalesQuotation) -> SalesQuotation:
    """
    Clone quotation: new sq_number, version reset to 1, all comments stripped.
    """
    new_sq = get_next_sq_number(db)

    new_q = SalesQuotation(
        sq_number=new_sq,
        customer_id=source.customer_id,
        status=source.status,
    )
    db.add(new_q)
    db.flush()

    # pick latest version of source to copy
    latest = None
    for v in source.versions:
        if latest is None or v.version_number > latest.version_number:
            latest = v

    if latest:
        new_ver = SalesQuotationVersion(
            quotation_id=new_q.id,
            version_number=1,
            is_latest_version=True,
            is_published=False,
            sales_channel_id=latest.sales_channel_id,
            date_of_delivery=latest.date_of_delivery,
            guests=latest.guests,
            po_number=latest.po_number,
            event_id=latest.event_id,
            time_of_delivery=latest.time_of_delivery,
            stand_by_time=latest.stand_by_time,
            quotation_date=latest.quotation_date,
            url1=latest.url1,
            url2=latest.url2,
            url3=latest.url3,
            url4=latest.url4,
            introductory_text=latest.introductory_text,
            name=latest.name,
            email=latest.email,
            address_id=latest.address_id,
            contact_id=latest.contact_id,
            customer_note=None,
            has_new_customer_note=False,
            pickup=latest.pickup,
            pickup_date=latest.pickup_date,
            pickup_time=latest.pickup_time,
        )
        db.add(new_ver)
        db.flush()

        created_groups = []
        for group in latest.groups:
            new_g = SalesQuotationGroup(
                version_id=new_ver.id,
                name=group.name,
                sequence=group.sequence,
            )
            db.add(new_g)
            created_groups.append((group, new_g))

        # Flush once after all groups so their IDs are populated before adding items
        db.flush()

        for source_group, new_g in created_groups:
            for item in source_group.items:
                db.add(SalesQuotationItems(
                    group_id=new_g.id,
                    sequence=item.sequence,
                    nr=item.nr,
                    quantity=item.quantity,
                    price=item.price,
                    discount=item.discount,
                    tax=item.tax,
                    is_child=item.is_child,
                    article_id=item.article_id,
                    customer_note=None,
                ))

    return new_q


# ───────────────────────────────────────────
# Customer access helpers
# ───────────────────────────────────────────
def lookup_quotation_for_customer(db: Session, event_name: str, customer_name: str) -> SalesQuotation | None:
    """
    Find a quotation by matching event name and customer company.
    Requires the latest version to be linked to the named event and the quotation to be linked to the named customer.
    """
    return (
        db.query(SalesQuotation)
        .join(Customer, SalesQuotation.customer_id == Customer.id)
        .join(
            SalesQuotationVersion,
            (SalesQuotation.id == SalesQuotationVersion.quotation_id)
            & (SalesQuotationVersion.is_latest_version == True),  # noqa: E712
        )
        .join(Event, SalesQuotationVersion.event_id == Event.id)
        .filter(
            Customer.company.ilike(f"{customer_name}%"),
            Event.name.ilike(f"{event_name}%"),
        )
        .first()
    )



# ───────────────────────────────────────────
# Snapshot helper
# ───────────────────────────────────────────
def build_version_snapshot(version: SalesQuotationVersion) -> dict:
    """Build a JSON-serialisable snapshot of a version + groups + items.

    IDs are included so the snapshot can be used to reconstruct the exact
    state that was published, even after the live records are later edited.
    """
    return {
        "version_number": version.version_number,
        "sales_channel_id": version.sales_channel_id,
        "date_of_delivery": str(version.date_of_delivery) if version.date_of_delivery else None,
        "guests": version.guests,
        "po_number": version.po_number,
        "event_id": version.event_id,
        "time_of_delivery": version.time_of_delivery,
        "stand_by_time": version.stand_by_time,
        "quotation_date": str(version.quotation_date) if version.quotation_date else None,
        "url1": version.url1,
        "url2": version.url2,
        "url3": version.url3,
        "url4": version.url4,
        "introductory_text": version.introductory_text,
        "name": version.name,
        "email": version.email,
        "address_id": version.address_id,
        "contact_id": version.contact_id,
        "pickup": version.pickup.value if version.pickup else None,
        "pickup_date": str(version.pickup_date) if version.pickup_date else None,
        "pickup_time": version.pickup_time,
        "groups": [
            {
                "id": g.id,
                "version_id": g.version_id,
                "name": g.name,
                "sequence": g.sequence,
                "items": [
                    {
                        "id": i.id,
                        "group_id": i.group_id,
                        "sequence": i.sequence,
                        "nr": i.nr,
                        "quantity": i.quantity,
                        "price": i.price,
                        "discount": i.discount,
                        "tax": i.tax,
                        "is_child": i.is_child,
                        "article_id": i.article_id,
                        "customer_note": i.customer_note,
                    }
                    for i in g.items
                ],
            }
            for g in version.groups
        ],
    }
