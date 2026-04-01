import uuid
from urllib.parse import urlparse, unquote

import firebase_admin
from firebase_admin import credentials, storage

from app.core.config import settings

_initialized = False


def _init_firebase():
    global _initialized
    if not _initialized:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred, {"storageBucket": settings.FIREBASE_STORAGE_BUCKET})
        _initialized = True


def upload_file(file_bytes: bytes, filename: str, content_type: str) -> str:
    _init_firebase()
    folder = "prod" if settings.ENV == "prod" else "dev"
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    unique_name = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())
    path = f"{folder}/events/{unique_name}"
    bucket = storage.bucket()
    blob = bucket.blob(path)
    blob.upload_from_string(file_bytes, content_type=content_type)
    blob.make_public()
    return blob.public_url


def delete_file_by_url(url: str) -> None:
    if not url:
        return
    _init_firebase()
    try:
        parsed = urlparse(url)
        if "firebasestorage.googleapis.com" in parsed.netloc:
            # https://firebasestorage.googleapis.com/v0/b/{bucket}/o/{encoded_path}?...
            parts = parsed.path.split("/o/", 1)
            if len(parts) == 2:
                file_path = unquote(parts[1])
                storage.bucket().blob(file_path).delete()
        elif "storage.googleapis.com" in parsed.netloc:
            # https://storage.googleapis.com/{bucket}/{path}
            raw = parsed.path.lstrip("/")
            bucket_prefix = settings.FIREBASE_STORAGE_BUCKET + "/"
            file_path = raw[len(bucket_prefix):] if raw.startswith(bucket_prefix) else raw
            storage.bucket().blob(file_path).delete()
    except Exception:
        pass


def duplicate_file_by_url(url: str) -> str | None:
    if not url:
        return None
    _init_firebase()
    try:
        parsed = urlparse(url)
        file_path = None
        if "firebasestorage.googleapis.com" in parsed.netloc:
            parts = parsed.path.split("/o/", 1)
            if len(parts) == 2:
                file_path = unquote(parts[1])
        elif "storage.googleapis.com" in parsed.netloc:
            raw = parsed.path.lstrip("/")
            bucket_prefix = settings.FIREBASE_STORAGE_BUCKET + "/"
            file_path = raw[len(bucket_prefix):] if raw.startswith(bucket_prefix) else raw

        if not file_path:
            return None

        bucket = storage.bucket()
        source_blob = bucket.blob(file_path)
        
        if not source_blob.exists():
            return None
            
        folder = "prod" if settings.ENV == "prod" else "dev"
        ext = file_path.rsplit(".", 1)[-1] if "." in file_path else ""
        unique_name = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())
        new_path = f"{folder}/events/{unique_name}"
        
        new_blob = bucket.copy_blob(source_blob, bucket, new_path)
        new_blob.make_public()
        return new_blob.public_url
    except Exception:
        return None
