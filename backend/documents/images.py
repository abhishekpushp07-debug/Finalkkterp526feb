"""Checks what an uploaded file really is and makes a small preview for photos."""
import io

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 80_000_000
THUMB_EDGE = 480


def sniff(data):
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg", "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", "png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif", "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    if data[:5] == b"%PDF-":
        return "application/pdf", "pdf"
    raise HTTPException(400, "Only photos (JPG, PNG, WebP, GIF) and PDF files can be attached")


def preview(data):
    """Returns (webp thumbnail, width, height). The original is never changed."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image)
            width, height = image.size
            image = image.convert("RGB")
            image.thumbnail((THUMB_EDGE, THUMB_EDGE))
            out = io.BytesIO()
            image.save(out, "WEBP", quality=72, method=4)
            return out.getvalue(), width, height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "This photo is damaged or too large to open") from None
