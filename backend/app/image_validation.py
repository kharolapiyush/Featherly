"""Check uploaded files before they reach the model. Never trust the browser."""

import io

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from . import config

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}  # what Pillow reports after opening the file
MIN_SIDE = 64


def read_and_validate(file: UploadFile) -> bytes:
    """Return the file's bytes, or raise an HTTPException with a clear message."""
    # Read at most limit + 1 bytes so a huge upload can't fill memory.
    data = file.file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"Image is larger than {config.MAX_UPLOAD_MB:g} MB.",
        )

    # Check the real file contents, not just the name or Content-Type header.
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            width, height = img.size
            img.verify()  # detects many corrupted files
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This file can't be opened as an image.") from None

    if fmt not in ALLOWED_FORMATS:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"{fmt} images aren't supported. Upload a JPG, PNG or WEBP photo.",
        )
    if min(width, height) < MIN_SIDE:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Image is only {width}x{height} pixels; use at least {MIN_SIDE} pixels on each side.",
        )
    return data
