from app.api.dependencies import get_current_user
from typing import Optional
from sqlalchemy import insert, select
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.contact import Contact
from app.models.address import Address
from app.models.relationship import customer_contact, customer_address
from app.schemas.customer import CustomerCreate, CustomerUpdate, CustomerResponse, CustomerListResponse, CustomerSummaryResponse
from app.schemas.address import AddressListResponse
from app.schemas.contact import ContactListResponse
from app.crud.customer import get_customer_by_id, get_all_customers, create_customer, update_customer, delete_customer
from app.models.customer import Customer
from app.api.dependencies import RequireAccess
from app.utils.weclapp import weclapp_post, weclapp_put

customer_router = APIRouter()


def _get_linked_contacts(db: Session, customer_id: int) -> dict[int, Contact]:
    """Returns existing contacts keyed by sequence."""
    rows = db.execute(
        select(customer_contact.c.contact_id).where(customer_contact.c.customer_id == customer_id)
    ).fetchall()
    contacts = {}
    for (contact_id,) in rows:
        contact = db.query(Contact).filter(Contact.id == contact_id).first()
        if contact:
            contacts[contact.sequence] = contact
    return contacts


def _get_linked_addresses(db: Session, customer_id: int) -> dict[int, Address]:
    """Returns existing addresses keyed by sequence."""
    rows = db.execute(
        select(customer_address.c.address_id).where(customer_address.c.customer_id == customer_id)
    ).fetchall()
    addresses = {}
    for (address_id,) in rows:
        address = db.query(Address).filter(Address.id == address_id).first()
        if address:
            addresses[address.sequence] = address
    return addresses


def _sync_contacts(db: Session, customer_id: int, incoming: list, existing: dict[int, Contact]):
    incoming_sequences = {c.sequence for c in incoming}

    for contact_data in incoming:
        if contact_data.sequence in existing:
            # update in place — no new row
            for key, value in contact_data.model_dump().items():
                setattr(existing[contact_data.sequence], key, value)
        else:
            contact = Contact(**contact_data.model_dump())
            db.add(contact)
            db.flush()
            db.execute(insert(customer_contact).values(customer_id=customer_id, contact_id=contact.id))

    # delete contacts whose sequence is no longer in the incoming list
    for seq, contact in existing.items():
        if seq not in incoming_sequences:
            db.execute(
                customer_contact.delete().where(
                    (customer_contact.c.customer_id == customer_id) &
                    (customer_contact.c.contact_id == contact.id)
                )
            )
            db.delete(contact)


def _sync_addresses(db: Session, customer_id: int, incoming: list, existing: dict[int, Address]):
    incoming_sequences = {a.sequence for a in incoming}

    for address_data in incoming:
        if address_data.sequence in existing:
            # update in place — no new row
            for key, value in address_data.model_dump().items():
                setattr(existing[address_data.sequence], key, value)
        else:
            address = Address(**address_data.model_dump())
            db.add(address)
            db.flush()
            db.execute(insert(customer_address).values(customer_id=customer_id, address_id=address.id))

    # delete addresses whose sequence is no longer in the incoming list
    for seq, address in existing.items():
        if seq not in incoming_sequences:
            db.execute(
                customer_address.delete().where(
                    (customer_address.c.customer_id == customer_id) &
                    (customer_address.c.address_id == address.id)
                )
            )
            db.delete(address)


def _build_weclapp_addresses(addresses: list) -> list:
    parts = []
    for addr in addresses:
        if addr.billing_street:
            parts.append({
                "street1": addr.billing_street,
                "zipcode": addr.billing_zip_code,
                "city": addr.billing_city,
                "countryCode": addr.billing_country,
                "invoiceAddress": True,
                "primaryAddress": addr.sequence == 1,
            })
        if addr.shipping_street:
            parts.append({
                "street1": addr.shipping_street,
                "zipcode": addr.shipping_zip_code,
                "city": addr.shipping_city,
                "countryCode": addr.shipping_country,
                "deliveryAddress": True,
            })
    return parts


@customer_router.get("/summary", response_model=CustomerSummaryResponse)
def list_customers_summary(
    search: Optional[str] = None,
    # current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Customer)
    if search:
        query = query.filter(Customer.company.ilike(f"%{search}%"))
    customers = query.limit(4).all()
    return CustomerSummaryResponse(message="Customers fetched successfully", data=customers)


@customer_router.get("/", response_model=CustomerListResponse)
def list_customers(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,company,contacts"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    customers = get_all_customers(db, fields=field_list)
    return CustomerListResponse(message="Customers fetched successfully", data=customers)


@customer_router.get("/{id}", response_model=CustomerResponse)
def get_customer(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer = get_customer_by_id(db, id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return CustomerResponse(message="Customer fetched successfully", data=customer)


# ─────────────────────────────────────────
# GET all addresses for a customer
# ─────────────────────────────────────────
@customer_router.get("/{id}/addresses", response_model=AddressListResponse)
def get_customer_addresses(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all addresses linked to a customer, ordered by sequence."""
    customer = get_customer_by_id(db, id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    linked = _get_linked_addresses(db, id)  # dict keyed by sequence
    addresses = sorted(linked.values(), key=lambda a: a.sequence)
    return AddressListResponse(message="Addresses fetched successfully", data=addresses)


# ─────────────────────────────────────────
# GET all contacts for a customer
# ─────────────────────────────────────────
@customer_router.get("/{id}/contacts", response_model=ContactListResponse)
def get_customer_contacts(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all contacts linked to a customer, ordered by sequence."""
    customer = get_customer_by_id(db, id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    linked = _get_linked_contacts(db, id)  # dict keyed by sequence
    contacts = sorted(linked.values(), key=lambda c: c.sequence)
    return ContactListResponse(message="Contacts fetched successfully", data=contacts)


@customer_router.post("/", response_model=CustomerResponse)
def create(
    data: CustomerCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    primary_contact = next((c for c in data.contacts if c.sequence == 1), None)
    weclapp_payload = {
        "company": data.company,
        "email": data.email,
        "website": data.website,
        "customerInternalNote": data.internal_note,
        "customer": True,
        "partyType": "ORGANIZATION",
    }
    if primary_contact:
        weclapp_payload["firstName"] = primary_contact.primary_first_name
        weclapp_payload["lastName"] = primary_contact.primary_last_name
        weclapp_payload["phone"] = primary_contact.primary_phone

    weclapp_addresses = _build_weclapp_addresses(data.addresses)
    if weclapp_addresses:
        weclapp_payload["addresses"] = weclapp_addresses

    try:
        result = weclapp_post("/party", weclapp_payload)
        weclapp_id = int(result["id"])
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weclapp customer creation failed: {str(e)}")

    customer = Customer(
        weclapp_id=weclapp_id,
        company=data.company,
        email=data.email,
        website=data.website,
        internal_note=data.internal_note,
        sales_channel_id=data.sales_channel_id,
    )
    customer = create_customer(db, customer)

    _sync_contacts(db, customer.id, data.contacts, {})
    _sync_addresses(db, customer.id, data.addresses, {})

    db.commit()
    db.refresh(customer)
    return CustomerResponse(message="Customer created successfully", data=customer)


@customer_router.put("/{id}", response_model=CustomerResponse)
def update(
    id: int,
    data: CustomerUpdate,
    current_user: User = Depends(RequireAccess("/customers")),
    db: Session = Depends(get_db),
):
    customer = get_customer_by_id(db, id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    primary_contact = next((c for c in data.contacts if c.sequence == 1), None)
    weclapp_payload = {
        "company": data.company,
        "email": data.email,
        "website": data.website,
        "customerInternalNote": data.internal_note,
    }
    if primary_contact:
        weclapp_payload["firstName"] = primary_contact.primary_first_name
        weclapp_payload["lastName"] = primary_contact.primary_last_name
        weclapp_payload["phone"] = primary_contact.primary_phone

    weclapp_addresses = _build_weclapp_addresses(data.addresses)
    if weclapp_addresses:
        weclapp_payload["addresses"] = weclapp_addresses

    if customer.weclapp_id:
        try:
            weclapp_put(f"/party/id/{customer.weclapp_id}", weclapp_payload)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Weclapp customer update failed: {str(e)}")

    customer.company = data.company
    customer.email = data.email
    customer.website = data.website
    customer.internal_note = data.internal_note
    customer.sales_channel_id = data.sales_channel_id

    existing_contacts = _get_linked_contacts(db, customer.id)
    existing_addresses = _get_linked_addresses(db, customer.id)

    _sync_contacts(db, customer.id, data.contacts, existing_contacts)
    _sync_addresses(db, customer.id, data.addresses, existing_addresses)

    update_customer(db, customer)
    return CustomerResponse(message="Customer updated successfully", data=customer)


@customer_router.delete("/{id}", response_model=CustomerResponse)
def delete(
    id: int,
    current_user: User = Depends(RequireAccess("/customers")),
    db: Session = Depends(get_db),
):
    customer = get_customer_by_id(db, id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    customer = delete_customer(db, customer)
    return CustomerResponse(message="Customer deleted successfully", data=customer)
