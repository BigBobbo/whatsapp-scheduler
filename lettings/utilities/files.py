"""Uploads: validation, unguessable storage names and access-checked downloads.

Used by utilities (bill documents, meter photos) and deposits (deduction evidence). Files are
only ever served through views that check the organisation (or the tenant's own membership)
first; never link to ``file.url`` directly.
"""

import os
import re
import secrets

from django.core.exceptions import SuspiciousFileOperation, ValidationError
from django.core.validators import FileExtensionValidator
from django.forms import ClearableFileInput
from django.http import FileResponse, Http404
from django.utils.text import get_valid_filename

from core.utils import today

MAX_UPLOAD_MB = 10
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

DOCUMENT_EXTENSIONS = ["pdf", "jpg", "jpeg", "png", "webp"]
IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]

# Only these types are ever served inline; anything else is forced to download.
INLINE_TYPES = {
    "pdf": "application/pdf",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}

_TOKEN_PREFIX = re.compile(r"^[0-9a-f]{16}-")

validate_document_extension = FileExtensionValidator(
    DOCUMENT_EXTENSIONS, message="Upload a PDF or a photo (JPG, PNG or WebP)."
)
validate_image_extension = FileExtensionValidator(IMAGE_EXTENSIONS, message="Upload a photo (JPG, PNG or WebP).")


def _is_new_upload(value) -> bool:
    """True for a file just uploaded in this request (not one already in storage)."""
    return bool(value) and getattr(value, "_committed", True) is False


def validate_upload_size(value):
    if _is_new_upload(value) and value.size > MAX_UPLOAD_BYTES:
        raise ValidationError(f"Files can be up to {MAX_UPLOAD_MB} MB. Try a smaller scan or photo.")


def validate_document_content(value):
    """Check a new upload really is a PDF or an image, whatever its name says."""
    if not _is_new_upload(value):
        return
    ext = os.path.splitext(value.name)[1].lower().lstrip(".")
    upload = value.file
    try:
        upload.seek(0)
        if ext == "pdf":
            if not upload.read(5).startswith(b"%PDF-"):
                raise ValidationError(
                    "This file doesn't look like a PDF. Upload the PDF from your supplier or a photo."
                )
            return
        from PIL import Image

        try:
            with Image.open(upload) as image:
                image.verify()
        except Exception as exc:  # Pillow raises many different errors for bad images
            raise ValidationError("This photo couldn't be read. Upload a JPG, PNG or WebP image, or a PDF.") from exc
    finally:
        upload.seek(0)


def random_upload_name(folder: str, filename: str) -> str:
    """``<folder>/<year>/<16 hex chars>-<clean original name>``: unguessable but still readable."""
    root, ext = os.path.splitext(os.path.basename(filename or ""))
    try:
        root = get_valid_filename(root)[:60]
    except SuspiciousFileOperation:
        root = ""
    ext = ext.lower() if re.fullmatch(r"\.[a-z0-9]{1,5}", ext.lower()) else ""
    return f"{folder}/{today().year}/{secrets.token_hex(8)}-{root or 'file'}{ext}"


def display_name(field_file) -> str:
    """The original file name, without the random prefix added on upload."""
    base = os.path.basename(field_file.name or "")
    return _TOKEN_PREFIX.sub("", base) or "file"


def serve_file(field_file, *, attachment: bool = False) -> FileResponse:
    """Stream a stored file after the caller has checked access. 404 if there's no file."""
    if not field_file or not field_file.name:
        raise Http404("No file has been uploaded.")
    ext = os.path.splitext(field_file.name)[1].lower().lstrip(".")
    content_type = INLINE_TYPES.get(ext)
    try:
        handle = field_file.storage.open(field_file.name, "rb")
    except OSError as exc:
        raise Http404("This file is no longer available.") from exc
    response = FileResponse(
        handle,
        as_attachment=attachment or content_type is None,
        filename=display_name(field_file),
        content_type=content_type or "application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


class ProtectedFileInput(ClearableFileInput):
    """``ClearableFileInput`` that never links to the raw media URL: uploads are only ever served
    through access-checked views, so pass that view's URL as ``download_url``."""

    template_name = "utilities/widgets/protected_file_input.html"

    def __init__(self, attrs=None, download_url=""):
        super().__init__(attrs)
        self.download_url = download_url

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context["widget"]["download_url"] = self.download_url
        context["widget"]["display_name"] = display_name(value) if self.is_initial(value) else ""
        return context
