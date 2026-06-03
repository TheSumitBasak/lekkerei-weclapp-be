from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional, List
from fastapi.concurrency import run_in_threadpool

from app.db.session import get_db
from app.models.events import Event
from app.models.user import User
from app.schemas.event import EventDataResponse, EventListResponse
from app.crud.event import (
    get_event_by_id,
    get_all_events,
    create_event,
    update_event,
    delete_event,
)
from app.api.dependencies import RequireAccess
from app.utils.firebase import upload_file, delete_file_by_url, duplicate_file_by_url

event_router = APIRouter()

# =========================
# CONFIG
# =========================
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 15 * 1024 * 1024  # 5MB


# =========================
# FORMS
# =========================
class EventCreateForm:
    def __init__(
        self,
        name: str = Form(...),
        file1: Optional[UploadFile] = File(None),
        file2: Optional[UploadFile] = File(None),
        file3: Optional[UploadFile] = File(None),
        file4: Optional[UploadFile] = File(None),
    ):
        self.name = name
        self.files = [file1, file2, file3, file4]


class EventUpdateForm:
    def __init__(
        self,
        name: str = Form(...),
        file1: Optional[UploadFile] = File(None),
        file2: Optional[UploadFile] = File(None),
        file3: Optional[UploadFile] = File(None),
        file4: Optional[UploadFile] = File(None),
    ):
        self.name = name
        self.files = [file1, file2, file3, file4]


# =========================
# HELPERS
# =========================
async def validate_file(file: UploadFile, content: bytes):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large")


async def upload_to_firebase(file: UploadFile) -> str:
    content = await file.read()

    await validate_file(file, content)

    url = await run_in_threadpool(
        upload_file,
        content,
        file.filename,
        file.content_type,
        "events",
    )
    return url


async def safe_delete(url: Optional[str]):
    if not url:
        return
    try:
        await run_in_threadpool(delete_file_by_url, url)
    except Exception:
        # Avoid breaking request if delete fails
        pass


async def handle_file_update(
    new_file: Optional[UploadFile],
    old_url: Optional[str],
) -> Optional[str]:
    if not new_file:
        return old_url

    new_url = await upload_to_firebase(new_file)

    # delete old only after successful upload
    await safe_delete(old_url)

    return new_url


# =========================
# ROUTES
# =========================
@event_router.get("/", response_model=EventListResponse)
def list_events(
    fields: Optional[str] = Query(None, description="Comma-separated column names, e.g. id,name,url1"),
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    field_list = [f.strip() for f in fields.split(",")] if fields else None
    events = get_all_events(db, fields=field_list)
    return EventListResponse(message="Events fetched successfully", data=events)


@event_router.get("/{id}", response_model=EventDataResponse)
def get_event(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    event = get_event_by_id(db, id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return EventDataResponse(message="Event fetched successfully", data=event)


@event_router.post("/", response_model=EventDataResponse)
async def create(
    form: EventCreateForm = Depends(),
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    urls: List[Optional[str]] = []

    for file in form.files:
        if file:
            urls.append(await upload_to_firebase(file))
        else:
            urls.append(None)

    event = Event(
        name=form.name,
        url1=urls[0],
        url2=urls[1],
        url3=urls[2],
        url4=urls[3],
    )

    event = create_event(db, event)

    return EventDataResponse(message="Event created successfully", data=event)


@event_router.put("/{id}", response_model=EventDataResponse)
async def update(
    id: int,
    form: EventUpdateForm = Depends(),
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    event = get_event_by_id(db, id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    event.name = form.name

    current_urls = [event.url1, event.url2, event.url3, event.url4]

    updated_urls = []
    for new_file, old_url in zip(form.files, current_urls):
        updated_urls.append(await handle_file_update(new_file, old_url))

    event.url1, event.url2, event.url3, event.url4 = updated_urls

    event = update_event(db, event)

    return EventDataResponse(message="Event updated successfully", data=event)


@event_router.post("/{id}/duplicate", response_model=EventDataResponse)
async def duplicate_event(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    event = get_event_by_id(db, id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    new_urls = []
    for url in [event.url1, event.url2, event.url3, event.url4]:
        if url:
            new_url = await run_in_threadpool(duplicate_file_by_url, url)
            new_urls.append(new_url)
        else:
            new_urls.append(None)

    new_event = Event(
        name=f"{event.name} (Copy)",
        url1=new_urls[0],
        url2=new_urls[1],
        url3=new_urls[2],
        url4=new_urls[3],
    )

    new_event = create_event(db, new_event)
    return EventDataResponse(message="Event duplicated successfully", data=new_event)


@event_router.delete("/{id}", response_model=EventDataResponse)
async def delete(
    id: int,
    current_user: User = Depends(RequireAccess("/dashboard/settings/events")),
    db: Session = Depends(get_db),
):
    event = get_event_by_id(db, id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # delete all files safely
    await safe_delete(event.url1)
    await safe_delete(event.url2)
    await safe_delete(event.url3)
    await safe_delete(event.url4)

    event = delete_event(db, event)

    return EventDataResponse(message="Event deleted successfully", data=event)