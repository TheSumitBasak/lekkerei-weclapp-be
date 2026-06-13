import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import insert
from sqlalchemy.orm import Session
from app.db.session import SessionLocal, get_db

CUSTOMER_SYNC_CONCURRENCY = 20
from app.models.tax import Tax
from app.models.unit import Unit
from app.models.sales_channel import SalesChannel
from app.models.article import Article
from app.models.sales_bill_of_materials_items import SalesBillOfMaterialsItem
from app.models.customer import Customer
from app.models.contact import Contact
from app.models.address import Address
from app.models.relationship import customer_contact, customer_address
from app.models.user import User
from app.schemas.base import ResponseBase
from app.api.dependencies import get_current_user
from app.utils.weclapp import weclapp_get, weclapp_fetch_all
from app.core.enum import ArticleType
from app.crud.tax import get_tax_by_weclapp_id
from app.crud.unit import get_unit_by_weclapp_id
from app.crud.sales_channel import get_sales_channel_by_weclapp_key
from app.crud.article import get_article_by_weclapp_id
from app.crud.customer import get_customer_by_weclapp_id
from app.crud.contact import delete_contacts_for_customer
from app.crud.address import delete_addresses_for_customer

logger = logging.getLogger(__name__)

weclapp_sync_router = APIRouter()


def _sync_taxes(db: Session) -> dict:
    raw = weclapp_get("/tax")
    items = raw.get("result", [])
    created = updated = 0
    for item in items:
        weclapp_id = int(item["id"])
        tax = get_tax_by_weclapp_id(db, weclapp_id)
        tax_value = item.get("taxValue")
        percentage = float(tax_value) if tax_value else 0.0
        if tax:
            tax.name = item.get("name", tax.name)
            tax.percentage = percentage
            updated += 1
        else:
            db.add(Tax(weclapp_id=weclapp_id, name=item.get("name"), percentage=percentage))
            created += 1
    db.commit()
    return {"created": created, "updated": updated}


def _sync_sales_channels(db: Session) -> dict:
    logger.info("Syncing sales channels from Weclapp...")
    raw = weclapp_get("/salesChannel/activeSalesChannels")
    items = raw.get("result", [])
    logger.info("Fetched %d sales channel(s) from Weclapp", len(items))
    created = updated = 0
    for item in items:
        weclapp_key = item.get("key")
        if not weclapp_key:
            continue
        channel = get_sales_channel_by_weclapp_key(db, weclapp_key)
        if channel:
            channel.name = item.get("name", channel.name)
            updated += 1
        else:
            db.add(SalesChannel(weclapp_key=weclapp_key, name=item.get("name")))
            created += 1
    db.commit()
    logger.info("Sales channels sync done: created=%d, updated=%d", created, updated)
    return {"created": created, "updated": updated}


def _sync_units(db: Session) -> dict:
    items = weclapp_fetch_all("/unit")
    created = updated = 0
    for item in items:
        weclapp_id = int(item["id"])
        unit = get_unit_by_weclapp_id(db, weclapp_id)
        if unit:
            unit.unit = item.get("name", unit.unit)
            unit.description_de = item.get("description", unit.description_de)
            updated += 1
        else:
            db.add(Unit(
                weclapp_id=weclapp_id,
                unit=item.get("name"),
                description_de=item.get("description"),
                description_en=None,
            ))
            created += 1
    db.commit()
    return {"created": created, "updated": updated}


def _resolve_unit_id(db: Session, weclapp_unit_id: str | None) -> int | None:
    if not weclapp_unit_id:
        return None
    unit = get_unit_by_weclapp_id(db, int(weclapp_unit_id))
    return unit.id if unit else None


def _resolve_sales_channel_id(db: Session, weclapp_key: str | None) -> int | None:
    if not weclapp_key:
        return None
    channel = get_sales_channel_by_weclapp_key(db, weclapp_key)
    return channel.id if channel else None


def _get_main_image(article_images: list) -> str | None:
    for img in article_images:
        if img.get("mainImage"):
            return img.get("fileName")
    if article_images:
        return article_images[0].get("fileName")
    return None


def _map_article_type(raw_type: str | None) -> ArticleType | None:
    if not raw_type:
        return None
    try:
        return ArticleType(raw_type)
    except ValueError:
        return None


def _sync_articles(db: Session) -> dict:
    items = weclapp_fetch_all("/article")
    created = updated = 0

    # Pass 1: upsert all articles so every article exists before BOM links are created
    for item in items:
        weclapp_id = int(item["id"])
        article = get_article_by_weclapp_id(db, weclapp_id)

        base_unit_id = _resolve_unit_id(db, item.get("unitId"))
        main_image = _get_main_image(item.get("articleImages", []))
        article_type = _map_article_type(item.get("articleType"))

        if article:
            article.article_number = item.get("articleNumber", article.article_number)
            article.name = item.get("name", article.name)
            article.short_text_1 = item.get("shortDescription1", article.short_text_1)
            article.short_text_2 = item.get("shortDescription2", article.short_text_2)
            article.description = item.get("description", article.description)
            article.internal_note = item.get("internalNote", article.internal_note)
            article.long_text = item.get("longText", article.long_text)
            article.tags = item.get("tags", article.tags)
            article.is_active = item.get("active", article.is_active)
            article.article_type = article_type if article_type else article.article_type
            article.is_delivery_note = item.get("showOnDeliveryNote", article.is_delivery_note)
            article.is_sales_article = item.get("availableInSale", article.is_sales_article)
            article.is_production = item.get("productionArticle", article.is_production)
            if main_image:
                article.article_image = main_image
            if base_unit_id:
                article.base_unit_id = base_unit_id
            updated += 1
        else:
            db.add(Article(
                weclapp_id=weclapp_id,
                article_number=item.get("articleNumber", ""),
                name=item.get("name", ""),
                short_text_1=item.get("shortDescription1"),
                short_text_2=item.get("shortDescription2"),
                description=item.get("description"),
                internal_note=item.get("internalNote"),
                long_text=item.get("longText"),
                tags=item.get("tags"),
                is_active=item.get("active", True),
                article_type=article_type,
                is_delivery_note=item.get("showOnDeliveryNote"),
                is_sales_article=item.get("availableInSale"),
                is_production=item.get("productionArticle"),
                article_image=main_image,
                base_unit_id=base_unit_id,
            ))
            created += 1
    db.commit()

    # Pass 2: sync salesBillOfMaterialItems now that all articles exist
    bom_created = 0
    for item in items:
        bom_items = item.get("salesBillOfMaterialItems", [])
        if not bom_items:
            continue

        parent = get_article_by_weclapp_id(db, int(item["id"]))
        if not parent:
            continue

        db.query(SalesBillOfMaterialsItem).filter(
            SalesBillOfMaterialsItem.parent_article_id == parent.id
        ).delete()

        for bom in bom_items:
            child_weclapp_id = bom.get("articleId")
            if not child_weclapp_id:
                continue
            child = get_article_by_weclapp_id(db, int(child_weclapp_id))
            if not child:
                continue
            quantity_raw = bom.get("quantity")
            db.add(SalesBillOfMaterialsItem(
                parent_article_id=parent.id,
                child_article_id=child.id,
                quantity=float(quantity_raw) if quantity_raw else None,
                sequence=bom.get("positionNumber"),
            ))
            bom_created += 1
    db.commit()

    return {"created": created, "updated": updated, "bom_items_synced": bom_created}


def _street(addr: dict | None) -> str | None:
    if not addr:
        return None
    parts = [addr.get("street1"), addr.get("street2")]
    return " ".join(p for p in parts if p) or None


def _build_addresses_for_customer(weclapp_addresses: list, customer_id: int) -> list[Address]:
    """Build one Address row per weclapp address entry.

    A single weclapp address can be flagged as invoiceAddress, deliveryAddress,
    or both.  We populate the corresponding billing/shipping columns accordingly
    so that all address roles are preserved.
    """
    addresses = []
    for seq, addr in enumerate(weclapp_addresses, start=1):
        is_invoice = bool(addr.get("invoiceAddress"))
        is_delivery = bool(addr.get("deliveryAddress"))

        # Skip entries that carry no role at all
        if not is_invoice and not is_delivery:
            continue

        addresses.append(Address(
            customer_id=customer_id,
            sequence=seq,
            # Billing fields – populated when this entry acts as an invoice address
            billing_street=_street(addr) if is_invoice else None,
            billing_zip_code=addr.get("zipcode") if is_invoice else None,
            billing_city=addr.get("city") if is_invoice else None,
            billing_country=addr.get("countryCode") if is_invoice else None,
            # Shipping fields – populated when this entry acts as a delivery address
            shipping_street=_street(addr) if is_delivery else None,
            shipping_zip_code=addr.get("zipcode") if is_delivery else None,
            shipping_city=addr.get("city") if is_delivery else None,
            shipping_country=addr.get("countryCode") if is_delivery else None,
        ))
    return addresses


def _build_contact(party: dict, weclapp_addresses: list, sequence: int) -> Contact:
    # Use the first invoice address for billing contact details (if any)
    invoice_addr = next((a for a in weclapp_addresses if a.get("invoiceAddress")), None)
    return Contact(
        sequence=sequence,
        primary_first_name=party.get("firstName"),
        primary_last_name=party.get("lastName"),
        primary_email=party.get("email"),
        primary_phone=party.get("phone") or party.get("mobilePhone1"),
        billing_first_name=invoice_addr.get("firstName") if invoice_addr else None,
        billing_last_name=invoice_addr.get("lastName") if invoice_addr else None,
        billing_email=party.get("email"),
        billing_phone=invoice_addr.get("phoneNumber") if invoice_addr else None,
    )


def _process_single_customer(item: dict, idx: int, total: int, contact_parties_map: dict) -> str:
    """Process one customer in its own DB session. Returns 'created' or 'updated'."""
    weclapp_id = int(item["id"])
    company_name = item.get("company") or item.get("lastName") or f"id={weclapp_id}"
    logger.info("[%d/%d] Processing customer weclapp_id=%d (%s)", idx, total, weclapp_id, company_name)

    contacts = item.get("contacts") or []
    weclapp_contact_parties = [
        contact_parties_map[c["id"]]
        for c in contacts
        if c["id"] in contact_parties_map
    ]

    db = SessionLocal()
    try:
        sales_channel_id = _resolve_sales_channel_id(db, item.get("customerSalesChannel"))
        customer = get_customer_by_weclapp_id(db, weclapp_id)

        if customer:
            customer.company = item.get("company") or item.get("lastName") or customer.company
            customer.email = item.get("email", customer.email)
            customer.website = item.get("website", customer.website)
            customer.internal_note = item.get("customerInternalNote", customer.internal_note)
            if sales_channel_id:
                customer.sales_channel_id = sales_channel_id
            action = "updated"
            logger.info("  [%d] Updated existing customer id=%d", weclapp_id, customer.id)
        else:
            customer = Customer(
                weclapp_id=weclapp_id,
                company=item.get("company") or item.get("lastName") or "",
                email=item.get("email"),
                website=item.get("website"),
                internal_note=item.get("customerInternalNote"),
                sales_channel_id=sales_channel_id,
            )
            db.add(customer)
            db.flush()
            action = "created"
            logger.info("  [%d] Created new customer id=%d", weclapp_id, customer.id)

        db.flush()

        weclapp_addresses = item.get("addresses", [])
        logger.info("  [%d] Replacing contacts and addresses (addresses=%d)", weclapp_id, len(weclapp_addresses))
        delete_contacts_for_customer(db, customer.id)
        delete_addresses_for_customer(db, customer.id)

        parties_to_sync = weclapp_contact_parties if weclapp_contact_parties else [item]
        for seq, party in enumerate(parties_to_sync, start=1):
            contact = _build_contact(party, weclapp_addresses, sequence=seq)
            db.add(contact)
            db.flush()
            db.execute(insert(customer_contact).values(customer_id=customer.id, contact_id=contact.id))
        logger.info("  [%d] Synced %d contact(s)", weclapp_id, len(parties_to_sync))

        addr_objs = _build_addresses_for_customer(weclapp_addresses, customer_id=customer.id)
        for addr_obj in addr_objs:
            db.add(addr_obj)
            db.flush()
            db.execute(insert(customer_address).values(customer_id=customer.id, address_id=addr_obj.id))
        logger.info("  [%d] Synced %d address(es)", weclapp_id, len(addr_objs))

        db.commit()
        return action
    except Exception:
        db.rollback()
        logger.exception("  [%d] Failed — rolled back", weclapp_id)
        raise
    finally:
        db.close()


def _sync_customers() -> dict:
    logger.info("Starting customer sync: fetching all parties from Weclapp...")
    items = weclapp_fetch_all("/party", extra_params={"customer-eq": "true", "partyType-eq": "ORGANIZATION"})
    total = len(items)
    logger.info("Fetched %d customer(s) from Weclapp — processing with concurrency=%d", total, CUSTOMER_SYNC_CONCURRENCY)

    all_contact_ids = {c["id"] for item in items for c in (item.get("contacts") or [])}
    contact_parties_map: dict = {}
    if all_contact_ids:
        logger.info(
            "Fetching %d unique contact party(ies) from Weclapp in batches",
            len(all_contact_ids),
        )

        contact_parties_map = {}

        if all_contact_ids:
            all_contact_ids = list(all_contact_ids)  # or sorted(all_contact_ids)

        batch_size = 500

        for i in range(0, len(all_contact_ids), batch_size):
            batch_ids = all_contact_ids[i:i + batch_size]

            ids_str = ", ".join(f'"{cid}"' for cid in batch_ids)

            logger.info(
                "Fetching batch %d-%d (%d IDs)",
                i + 1,
                min(i + batch_size, len(all_contact_ids)),
                len(batch_ids),
            )

            parties = weclapp_fetch_all(
                "/party",
                extra_params={
                    "filter": f'(id in [{ids_str}])'
                }
            )

            contact_parties_map.update(
                {party["id"]: party for party in parties}
            )

        logger.info(
            "Fetched %d contact party(ies)",
            len(contact_parties_map),
        )

    created = updated = failed = 0
    with ThreadPoolExecutor(max_workers=CUSTOMER_SYNC_CONCURRENCY) as executor:
        futures = {
            executor.submit(_process_single_customer, item, idx, total, contact_parties_map): item
            for idx, item in enumerate(items, start=1)
        }
        for future in as_completed(futures):
            try:
                action = future.result()
                if action == "created":
                    created += 1
                else:
                    updated += 1
            except Exception:
                failed += 1

    logger.info("Customer sync complete: created=%d, updated=%d, failed=%d", created, updated, failed)
    return {"created": created, "updated": updated, "failed": failed}


def _run_customer_sync_background() -> None:
    db = SessionLocal()
    try:
        logger.info("Background customer sync started")
        sales_channels = _sync_sales_channels(db)
        logger.info("Background sync — sales channels done: %s", sales_channels)
    except Exception:
        logger.exception("Background customer sync failed during sales channel sync")
        return
    finally:
        db.close()

    try:
        customers = _sync_customers()
        logger.info("Background sync — customers done: %s", customers)
        logger.info("Background customer sync finished successfully")
    except Exception:
        logger.exception("Background customer sync failed")


@weclapp_sync_router.post("/articles", response_model=ResponseBase[dict])
def sync_articles_from_weclapp(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        taxes = _sync_taxes(db)
        sales_channels = _sync_sales_channels(db)
        units = _sync_units(db)
        articles = _sync_articles(db)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weclapp article sync failed: {str(e)}")

    return ResponseBase(
        message="Weclapp article sync completed successfully",
        data={
            "taxes": taxes,
            "sales_channels": sales_channels,
            "units": units,
            "articles": articles,
        },
    )


@weclapp_sync_router.post("/customers", response_model=ResponseBase[dict])
def sync_customers_from_weclapp(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
):
    background_tasks.add_task(_run_customer_sync_background)
    logger.info("Customer sync enqueued as background task by user=%s", current_user.id)
    return ResponseBase(
        message="Weclapp customer sync started in the background",
        data={"status": "running"},
    )
