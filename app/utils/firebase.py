import io
import logging
import threading
import uuid
from urllib.parse import urlparse, unquote

import firebase_admin
from firebase_admin import credentials, storage

from app.core.config import settings

logger = logging.getLogger(__name__)

_initialized = False
_lock = threading.Lock()


def _init_firebase():
    """Thread-safe Firebase initialization using double-checked locking."""
    global _initialized
    if _initialized:
        return
    with _lock:
        if not _initialized:
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred, {"storageBucket": settings.FIREBASE_STORAGE_BUCKET})
            _initialized = True


try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None
    ImageOps = None


def _process_image(file_bytes: bytes, content_type: str) -> bytes:
    if not Image:
        return file_bytes
    if not content_type.startswith("image/") or content_type in ("image/svg+xml", "image/gif"):
        return file_bytes
    try:
        img = Image.open(io.BytesIO(file_bytes))
        img = ImageOps.exif_transpose(img)
        img.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        out_io = io.BytesIO()
        fmt = "JPEG"
        if content_type == "image/png":
            fmt = "PNG"
        elif content_type in ["image/jpeg", "image/jpg"]:
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            fmt = "JPEG"
        elif content_type == "image/webp":
            fmt = "WEBP"
        kwargs = {}
        if fmt in ["JPEG", "WEBP"]:
            kwargs["quality"] = 80
            if fmt == "JPEG":
                kwargs["optimize"] = True
        img.save(out_io, format=fmt, **kwargs)
        return out_io.getvalue()
    except Exception as e:
        logger.warning("Image processing failed, using original bytes: %s", e)
        return file_bytes


def upload_file(file_bytes: bytes, filename: str, content_type: str, subfolder: str = "events") -> str:
    """Upload a file to Firebase Storage and return its public URL.

    Args:
        file_bytes: Raw file bytes.
        filename: Original filename (used to extract the extension).
        content_type: MIME type of the file.
        subfolder: Storage subfolder within the env prefix (e.g. 'events', 'quotations').
    """
    _init_firebase()
    # Only run image processing for actual image content types
    if content_type.startswith("image/"):
        file_bytes = _process_image(file_bytes, content_type)
    folder = "prod" if settings.ENV == "prod" else "dev"
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    unique_name = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())
    path = f"{folder}/{subfolder}/{unique_name}"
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
    except Exception as e:
        logger.warning("Firebase delete_file_by_url failed for %s: %s", url, e)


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
        parts = file_path.split("/")
        subfolder = parts[1] if len(parts) > 2 else "events"
        new_path = f"{folder}/{subfolder}/{unique_name}"

        new_blob = bucket.copy_blob(source_blob, bucket, new_path)
        new_blob.make_public()
        return new_blob.public_url
    except Exception as e:
        logger.warning("Firebase duplicate_file_by_url failed for %s: %s", url, e)
        return None
