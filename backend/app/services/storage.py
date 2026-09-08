"""One local storage implementation for legacy attachments and V2 documents."""
import mimetypes
import re
import uuid
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.config import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".zip", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt"}
UPLOAD_DIR = Path(settings.upload_dir)


def safe_path(stored_filename, directory=None):
    root = Path(directory or UPLOAD_DIR).resolve()
    # Stored names originate from UUIDs or retained V1 metadata, never request paths.
    if not stored_filename or "/" in stored_filename or "\\" in stored_filename or ":" in stored_filename or stored_filename in {".", ".."}:
        raise HTTPException(400, "Invalid stored file reference")
    path = (root / stored_filename).resolve()
    if path.parent != root:
        raise HTTPException(400, "Invalid stored file reference")
    return path


def original_name(value):
    # Preserve the human filename while removing paths and control characters.
    name = re.sub(r"[\x00-\x1f\x7f]", "", (value or "").replace("\\", "/").split("/")[-1]).strip()
    if not name or len(name) > 255:
        raise HTTPException(400, "A filename of at most 255 characters is required")
    return name


def validate_content(extension, head, supplied_type):
    guessed = mimetypes.guess_type("file" + extension)[0] or "application/octet-stream"
    if supplied_type and (supplied_type.startswith("text/html") or supplied_type in {"application/javascript", "text/javascript", "application/x-executable", "application/x-msdownload"}):
        raise HTTPException(400, "Unsupported content type")
    magic = {".pdf": lambda b: b.startswith(b"%PDF-"), ".png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": lambda b: b.startswith(b"\xff\xd8\xff"), ".jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
        ".gif": lambda b: b.startswith((b"GIF87a", b"GIF89a")), ".webp": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WEBP",
        ".zip": lambda b: b.startswith(b"PK"), ".docx": lambda b: b.startswith(b"PK"), ".xlsx": lambda b: b.startswith(b"PK"), ".pptx": lambda b: b.startswith(b"PK"),
        ".doc": lambda b: b.startswith(b"\xd0\xcf\x11\xe0"), ".xls": lambda b: b.startswith(b"\xd0\xcf\x11\xe0"), ".ppt": lambda b: b.startswith(b"\xd0\xcf\x11\xe0")}
    if extension in magic and not magic[extension](head):
        raise HTTPException(400, "File contents do not match its extension")
    if extension == ".txt" and (b"\x00" in head or head.startswith((b"MZ", b"\x7fELF"))):
        raise HTTPException(400, "Unsupported text file contents")
    return guessed


async def store_upload(file, directory=None):
    name = original_name(file.filename)
    extension = Path(name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "File extension is not allowed")
    root = Path(directory or UPLOAD_DIR)
    root.mkdir(parents=True, exist_ok=True)
    stored = uuid.uuid4().hex + extension
    path = safe_path(stored, root)
    maximum = settings.max_upload_mb * 1024 * 1024
    size, head = 0, b""
    try:
        with path.open("xb") as output:
            while chunk := await file.read(65536):
                size += len(chunk)
                if size > maximum:
                    raise HTTPException(400, f"File exceeds the {settings.max_upload_mb} MB limit")
                if not head:
                    head = chunk
                output.write(chunk)
        if not size:
            raise HTTPException(400, "Empty files are not supported")
        content_type = validate_content(extension, head, file.content_type)
        return {"original_filename": name, "stored_filename": stored, "content_type": content_type, "size": size}, path
    except Exception:
        path.unlink(missing_ok=True)
        raise


def download_file(stored, original, content_type=None, directory=None):
    path = safe_path(stored, directory)
    if not path.is_file():
        raise HTTPException(404, "File is missing from storage")
    return FileResponse(path, filename=original_name(original), media_type=content_type or "application/octet-stream",
        content_disposition_type="attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})
