from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.models.sales_quotation_template import SalesQuotationTemplate
from app.models.sales_quotation_group_template import SalesQuotationGroupTemplate
from app.models.sales_quotation_items_template import SalesQuotationItemsTemplate
from app.models.number_range import NumberRange
from app.core.enum import NumberRangeType


# ───────────────────────────────────────────
# SQT Number (uses NumberRange + row-level lock)
# ───────────────────────────────────────────
def get_next_sqt_number(db: Session) -> str:
    nr = db.execute(
        select(NumberRange)
        .where(NumberRange.name == NumberRangeType.QUOTATION_TEMPLATES)
        .with_for_update()
    ).scalar_one_or_none()

    if nr is None:
        count = db.execute(select(func.count(SalesQuotationTemplate.id))).scalar() or 0
        num = count + 1
        prefix = "SQT"
    else:
        if nr.current_number:
            try:
                num = int(nr.current_number) + 1
            except ValueError:
                num = int(nr.start_number or "1")
        else:
            num = int(nr.start_number or "1")

        prefix = (nr.prefix or "SQT").rstrip("/")
        nr.current_number = str(num)
        db.flush()

    return f"{prefix}/{num:05d}"


# ───────────────────────────────────────────
# Queries
# ───────────────────────────────────────────
def get_template_by_id(db: Session, id: int) -> SalesQuotationTemplate:
    return db.execute(
        select(SalesQuotationTemplate)
        .options(
            joinedload(SalesQuotationTemplate.groups)
            .joinedload(SalesQuotationGroupTemplate.items)
            .joinedload(SalesQuotationItemsTemplate.article)
        )
        .where(SalesQuotationTemplate.id == id)
    ).scalar_one_or_none()


def get_template_by_id_flat(db: Session, id: int) -> SalesQuotationTemplate:
    """Return template row only — no relationship loading."""
    return db.execute(
        select(SalesQuotationTemplate).where(SalesQuotationTemplate.id == id)
    ).scalar_one_or_none()


def update_template(db: Session, template: SalesQuotationTemplate) -> SalesQuotationTemplate:
    db.commit()
    db.refresh(template)
    return template


def delete_template(db: Session, template: SalesQuotationTemplate) -> SalesQuotationTemplate:
    db.delete(template)
    db.commit()
    return template


# ───────────────────────────────────────────
# Create from quotation version
# ───────────────────────────────────────────
def create_template_from_version(db: Session, version, name: str, sqt_number: str) -> SalesQuotationTemplate:
    """
    Build a SalesQuotationTemplate from a SalesQuotationVersion.
    Groups and items are copied; customer notes are stripped.
    """
    template = SalesQuotationTemplate(
        sqt_number=sqt_number,
        sales_channel_id=version.sales_channel_id,
        date_of_delivery=version.date_of_delivery,
        guests=version.guests,
        po_number=version.po_number,
        event_id=version.event_id,
        time_of_delivery=version.time_of_delivery,
        stand_by_time=version.stand_by_time,
        quotation_date=version.quotation_date,
        url1=version.url1,
        url2=version.url2,
        url3=version.url3,
        url4=version.url4,
        introductory_text=version.introductory_text,
        name=name,
        email=version.email,
    )
    db.add(template)
    db.flush()

    for group in version.groups:
        new_group = SalesQuotationGroupTemplate(
            sales_quotation_template_id=template.id,
            name=group.name,
            sequence=group.sequence,
        )
        db.add(new_group)
        db.flush()

        for item in group.items:
            db.add(SalesQuotationItemsTemplate(
                group_id=new_group.id,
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

    db.commit()
    db.refresh(template)
    return template


# ───────────────────────────────────────────
# Sync groups + items (update-in-place)
# ───────────────────────────────────────────
def sync_template_groups_and_items(db: Session, template: SalesQuotationTemplate, groups_data: list):
    existing_groups = {g.id: g for g in template.groups}
    incoming_group_ids = set()

    for gd in groups_data:
        group_id = getattr(gd, "id", None)
        if group_id and group_id in existing_groups:
            g = existing_groups[group_id]
            g.name = gd.name
            g.sequence = gd.sequence
            incoming_group_ids.add(group_id)
        else:
            g = SalesQuotationGroupTemplate(
                sales_quotation_template_id=template.id,
                name=gd.name,
                sequence=gd.sequence,
            )
            db.add(g)
            db.flush()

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
                db.add(SalesQuotationItemsTemplate(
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
                ))

        for iid, item in existing_items.items():
            if iid not in incoming_item_ids:
                db.delete(item)

    for gid, group in existing_groups.items():
        if gid not in incoming_group_ids:
            db.delete(group)

    db.flush()


# ───────────────────────────────────────────
# Duplicate
# ───────────────────────────────────────────
def duplicate_template(db: Session, source: SalesQuotationTemplate) -> SalesQuotationTemplate:
    """Clone template with a new sqt_number; customer notes stripped."""
    sqt_number = get_next_sqt_number(db)

    new_t = SalesQuotationTemplate(
        sqt_number=sqt_number,
        sales_channel_id=source.sales_channel_id,
        date_of_delivery=source.date_of_delivery,
        guests=source.guests,
        po_number=source.po_number,
        event_id=source.event_id,
        time_of_delivery=source.time_of_delivery,
        stand_by_time=source.stand_by_time,
        quotation_date=source.quotation_date,
        url1=source.url1,
        url2=source.url2,
        url3=source.url3,
        url4=source.url4,
        introductory_text=source.introductory_text,
        name=source.name,
        email=source.email,
    )
    db.add(new_t)
    db.flush()

    for group in source.groups:
        new_g = SalesQuotationGroupTemplate(
            sales_quotation_template_id=new_t.id,
            name=group.name,
            sequence=group.sequence,
        )
        db.add(new_g)
        db.flush()
        for item in group.items:
            db.add(SalesQuotationItemsTemplate(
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

    db.commit()
    db.refresh(new_t)
    return new_t
