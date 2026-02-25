"""Unit tests for app.utils.image (validate_image, compress_for_api, image_to_base64)."""
from __future__ import annotations

import base64
import io

import pytest
from PIL import Image

from app.core.exceptions import ImageProcessingError
from app.utils.image import (
    _API_SIZE_THRESHOLD,
    _MAX_BYTES,
    _MIN_DIMENSION,
    compress_for_api,
    image_to_base64,
    validate_image,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_jpeg(width: int = 200, height: int = 200) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(100, 150, 200)).save(buf, format="JPEG")
    return buf.getvalue()


def make_png(width: int = 200, height: int = 200) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(200, 100, 50)).save(buf, format="PNG")
    return buf.getvalue()


def make_bmp(width: int = 200, height: int = 200) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(0, 0, 0)).save(buf, format="BMP")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# validate_image tests
# ---------------------------------------------------------------------------

class TestValidateImage:
    def test_valid_jpeg_passes(self):
        validate_image(make_jpeg())  # should not raise

    def test_valid_png_passes(self):
        validate_image(make_png())  # should not raise

    def test_bmp_format_raises(self):
        with pytest.raises(ImageProcessingError, match="не поддерживается"):
            validate_image(make_bmp())

    def test_non_image_bytes_raises(self):
        with pytest.raises(ImageProcessingError):
            validate_image(b"this is not an image at all")

    def test_oversized_image_raises(self):
        """Data exceeding 20 MB limit should raise immediately."""
        huge = b"x" * (_MAX_BYTES + 1)
        with pytest.raises(ImageProcessingError, match="слишком большое"):
            validate_image(huge)

    def test_tiny_dimensions_raise(self):
        """Image smaller than minimum dimensions should raise."""
        small = make_jpeg(width=_MIN_DIMENSION - 1, height=_MIN_DIMENSION - 1)
        with pytest.raises(ImageProcessingError, match="слишком маленькое"):
            validate_image(small)

    def test_exact_minimum_dimensions_pass(self):
        """Image at exactly the minimum allowed dimensions should pass."""
        exact = make_jpeg(width=_MIN_DIMENSION, height=_MIN_DIMENSION)
        validate_image(exact)  # should not raise


# ---------------------------------------------------------------------------
# compress_for_api tests
# ---------------------------------------------------------------------------

class TestCompressForApi:
    def test_small_image_returned_unchanged(self):
        """Images below the API threshold are returned as-is."""
        data = make_jpeg(200, 200)
        assert len(data) < _API_SIZE_THRESHOLD
        result = compress_for_api(data)
        assert result == data

    def test_large_image_is_compressed(self):
        """Images above the API threshold are compressed to JPEG."""
        # Create a large uncompressed PNG
        buf = io.BytesIO()
        # A large image will produce a big file
        Image.new("RGB", (3000, 3000), color=(123, 45, 67)).save(buf, format="PNG")
        large_png = buf.getvalue()
        if len(large_png) <= _API_SIZE_THRESHOLD:
            pytest.skip("Could not generate image large enough for this test")

        result = compress_for_api(large_png)
        # Result should be a valid JPEG
        img = Image.open(io.BytesIO(result))
        assert img.format == "JPEG"

    def test_compressed_output_is_valid_jpeg(self):
        """compress_for_api always returns parseable image bytes."""
        data = make_jpeg(500, 500)
        result = compress_for_api(data)
        img = Image.open(io.BytesIO(result))
        assert img.format in {"JPEG", "PNG"}


# ---------------------------------------------------------------------------
# image_to_base64 tests
# ---------------------------------------------------------------------------

class TestImageToBase64:
    def test_returns_base64_string(self):
        data = b"hello world"
        result = image_to_base64(data)
        assert isinstance(result, str)
        assert base64.b64decode(result) == data

    def test_jpeg_roundtrip(self):
        data = make_jpeg()
        encoded = image_to_base64(data)
        decoded = base64.b64decode(encoded)
        assert decoded == data

    def test_no_data_uri_prefix(self):
        """image_to_base64 should NOT include 'data:image/...' prefix."""
        result = image_to_base64(b"test")
        assert not result.startswith("data:")
