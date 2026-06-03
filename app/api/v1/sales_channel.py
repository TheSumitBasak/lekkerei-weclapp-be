from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.sales_channel import SalesChannel
from app.models.user import User
from app.schemas.sales_channel import SalesChannelCreate, SalesChannelUpdate, SalesChannelResponse, SalesChannelListResponse
from app.crud.sales_channel import (
    get_sales_channel_by_id,
    get_all_sales_channels,
    create_sales_channel,
    update_sales_channel,
    delete_sales_channel,
)
from app.api.dependencies import RequireAccess
from app.utils.weclapp import weclapp_post

sales_channel_router = APIRouter()


@sales_channel_router.get("/", response_model=SalesChannelListResponse)
def list_sales_channels(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,name,is_bookmarked"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/sales-channels")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    sales_channels = get_all_sales_channels(db, fields=field_list)
    return SalesChannelListResponse(message="Sales channels fetched successfully", data=sales_channels)


@sales_channel_router.get("/{id}", response_model=SalesChannelResponse)
def get_sales_channel(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/sales-channels")), db: Session = Depends(get_db)):
    sales_channel = get_sales_channel_by_id(db, id)
    if not sales_channel:
        raise HTTPException(status_code=404, detail="Sales channel not found")
    return SalesChannelResponse(message="Sales channel fetched successfully", data=sales_channel)


@sales_channel_router.post("/", response_model=SalesChannelResponse)
def create(data: SalesChannelCreate, current_user: User = Depends(RequireAccess("/dashboard/settings/sales-channels")), db: Session = Depends(get_db)):
    try:
        result = weclapp_post("/salesChannel", {"name": data.name})
        weclapp_key = result.get("key")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weclapp sales channel creation failed: {str(e)}")
    sales_channel = SalesChannel(weclapp_key=weclapp_key, name=data.name, is_bookmarked=data.is_bookmarked)
    sales_channel = create_sales_channel(db, sales_channel)
    return SalesChannelResponse(message="Sales channel created successfully", data=sales_channel)


@sales_channel_router.put("/{id}", response_model=SalesChannelResponse)
def update(id: int, data: SalesChannelUpdate, current_user: User = Depends(RequireAccess("/dashboard/settings/sales-channels")), db: Session = Depends(get_db)):
    sales_channel = get_sales_channel_by_id(db, id)
    if not sales_channel:
        raise HTTPException(status_code=404, detail="Sales channel not found")
    for key, value in data.model_dump().items():
        setattr(sales_channel, key, value)
    sales_channel = update_sales_channel(db, sales_channel)
    return SalesChannelResponse(message="Sales channel updated successfully", data=sales_channel)


@sales_channel_router.delete("/{id}", response_model=SalesChannelResponse)
def delete(id: int, current_user: User = Depends(RequireAccess("/dashboard/settings/sales-channels")), db: Session = Depends(get_db)):
    sales_channel = get_sales_channel_by_id(db, id)
    if not sales_channel:
        raise HTTPException(status_code=404, detail="Sales channel not found")
    sales_channel = delete_sales_channel(db, sales_channel)
    return SalesChannelResponse(message="Sales channel deleted successfully", data=sales_channel)

