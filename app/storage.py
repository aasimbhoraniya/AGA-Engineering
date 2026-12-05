"""Persistent upload storage for Vercel, with local filesystem support."""

from pathlib import Path
from typing import Optional

from .config import settings
from .security import safe_storage_name


def _put_blob(pathname: str, data: bytes, content_type: str) -> None:
    from vercel.blob.sync import put_blob

    put_blob(pathname, data, access="private", content_type=content_type)


def _get_blob(pathname: str) -> bytes:
    from vercel.blob.sync import get_blob

    return get_blob(pathname, access="private").body


def save_public_upload(filename: str, data: bytes, content_type: str) -> str:
    extension = Path(filename).suffix.lower()
    stored_name = safe_storage_name(extension)
    if settings.IS_VERCEL:
        pathname = f"public/{stored_name}"
        _put_blob(pathname, data, content_type)
        return f"/uploads/{pathname}"

    (settings.PUBLIC_UPLOAD_DIR / stored_name).write_bytes(data)
    return f"/static/uploads/{stored_name}"


def save_private_upload(filename: str, data: bytes, content_type: str) -> str:
    extension = Path(filename).suffix.lower()
    stored_name = safe_storage_name(extension)
    if settings.IS_VERCEL:
        pathname = f"private/{stored_name}"
        _put_blob(pathname, data, content_type)
        return f"blob:{pathname}"

    (settings.PRIVATE_UPLOAD_DIR / stored_name).write_bytes(data)
    return stored_name


def read_private_upload(storage_key: str) -> Optional[bytes]:
    if storage_key.startswith("blob:"):
        pathname = storage_key[len("blob:"):]
        if not pathname.startswith("private/") or ".." in pathname.split("/"):
            return None
        from vercel.blob import BlobNotFoundError

        try:
            return _get_blob(pathname)
        except BlobNotFoundError:
            return None

    target = (settings.PRIVATE_UPLOAD_DIR / storage_key).resolve()
    if settings.PRIVATE_UPLOAD_DIR not in target.parents:
        return None
    return target.read_bytes() if target.is_file() else None


def read_public_upload(pathname: str) -> Optional[bytes]:
    if not pathname.startswith("public/") or ".." in pathname.split("/"):
        return None
    from vercel.blob import BlobNotFoundError

    try:
        return _get_blob(pathname)
    except BlobNotFoundError:
        return None
