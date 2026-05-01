from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any, BinaryIO, Dict

from fastapi import UploadFile

from app.core.config import settings


FILE_KIND = "file_ref"
_SAFE_NAME = re.compile(r"[^a-zA-Z0-9._-]+")
_TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".html", ".htm", ".xml", ".log"}


def _root() -> Path:
    root = Path(settings.file_storage_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe_filename(name: str | None) -> str:
    base = Path(name or "upload.bin").name
    cleaned = _SAFE_NAME.sub("_", base).strip("._")
    return cleaned or "upload.bin"


def _content_path(storage_key: str) -> Path:
    root = _root()
    path = (root / storage_key).resolve()
    if root not in path.parents and path != root:
        raise ValueError("Invalid file storage key.")
    return path


def _metadata_path(storage_key: str) -> Path:
    return _content_path(storage_key).with_suffix(_content_path(storage_key).suffix + ".meta.json")


def is_file_ref(value: Any) -> bool:
    return isinstance(value, dict) and value.get("kind") == FILE_KIND and bool(value.get("storage_key"))


async def save_upload(upload: UploadFile) -> Dict[str, Any]:
    filename = _safe_filename(upload.filename)
    storage_key = f"{uuid.uuid4().hex}/{filename}"
    path = _content_path(storage_key)
    path.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    with path.open("wb") as out:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > settings.max_upload_bytes:
                path.unlink(missing_ok=True)
                raise ValueError(
                    f"Uploaded file exceeds max size of {settings.max_upload_bytes} bytes."
                )
            out.write(chunk)

    file_ref = {
        "kind": FILE_KIND,
        "storage_key": storage_key,
        "filename": filename,
        "content_type": upload.content_type or "application/octet-stream",
        "size": total,
    }
    _metadata_path(storage_key).write_text(json.dumps(file_ref), encoding="utf-8")
    return file_ref


def load_file_ref(value: Any) -> Dict[str, Any]:
    if not is_file_ref(value):
        raise ValueError("Expected a file reference object.")
    storage_key = str(value["storage_key"])
    meta_path = _metadata_path(storage_key)
    if not meta_path.exists():
        raise FileNotFoundError(f"Stored file metadata not found for key {storage_key!r}.")
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    content_path = _content_path(storage_key)
    if not content_path.exists():
        raise FileNotFoundError(f"Stored file content not found for key {storage_key!r}.")
    return metadata


def open_file_ref(value: Any) -> tuple[Dict[str, Any], bytes]:
    metadata = load_file_ref(value)
    content = _content_path(str(metadata["storage_key"])).read_bytes()
    return metadata, content


def extract_text(value: Any) -> str:
    metadata, content = open_file_ref(value)
    if len(content) > settings.max_text_extract_bytes:
        raise ValueError(
            f"File is too large to process as text. Max is {settings.max_text_extract_bytes} bytes."
        )

    content_type = str(metadata.get("content_type") or "")
    suffix = Path(str(metadata.get("filename") or "")).suffix.lower()
    if not (content_type.startswith("text/") or suffix in _TEXT_EXTENSIONS):
        raise ValueError(
            f"File {metadata.get('filename')!r} is not a supported text file."
        )
    return content.decode("utf-8", errors="replace")
