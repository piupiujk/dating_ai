import base64
import io

from PIL import Image

from app.core.exceptions import ImageProcessingError

_ALLOWED_FORMATS = {"JPEG", "PNG"}
_MAX_BYTES = 20 * 1024 * 1024       # 20 MB
_API_SIZE_THRESHOLD = 4 * 1024 * 1024  # 4 MB — compress above this
_MIN_DIMENSION = 100


def validate_image(data: bytes) -> None:
    """Raise ImageProcessingError if *data* is not a valid JPEG/PNG within size limits."""
    if len(data) > _MAX_BYTES:
        raise ImageProcessingError(
            f"Изображение слишком большое ({len(data) // (1024 * 1024)} МБ). "
            "Максимальный размер — 20 МБ."
        )
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()  # verify does not load pixel data; re-open for size check
    except Exception:
        raise ImageProcessingError(
            "Не удалось прочитать изображение. Поддерживаются только JPEG и PNG."
        )

    img = Image.open(io.BytesIO(data))
    if img.format not in _ALLOWED_FORMATS:
        raise ImageProcessingError(
            f"Формат {img.format!r} не поддерживается. Используйте JPEG или PNG."
        )
    width, height = img.size
    if width < _MIN_DIMENSION or height < _MIN_DIMENSION:
        raise ImageProcessingError(
            f"Изображение слишком маленькое ({width}×{height}). "
            f"Минимальный размер — {_MIN_DIMENSION}×{_MIN_DIMENSION} пикселей."
        )


def compress_for_api(data: bytes) -> bytes:
    """Return *data* compressed to JPEG if it exceeds the API size threshold."""
    if len(data) <= _API_SIZE_THRESHOLD:
        return data
    img = Image.open(io.BytesIO(data)).convert("RGB")
    buf = io.BytesIO()
    quality = 85
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    result = buf.getvalue()
    # Reduce quality further until under threshold (floor at 50)
    while len(result) > _API_SIZE_THRESHOLD and quality > 50:
        quality -= 10
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        result = buf.getvalue()
    return result


def image_to_base64(data: bytes) -> str:
    """Return Base64-encoded string for *data* (no data-URI prefix)."""
    return base64.b64encode(data).decode("ascii")
