"""Unit tests for ScanService."""
from __future__ import annotations

import pytest
import pytest_asyncio

from app.core.exceptions import LimitExceededError
from app.services.scan import ScanService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FAKE_OPENERS = ["Hey, love your smile!", "What's your favourite travel spot?"]
FAKE_PROFILE = {"name": "Anna", "age": 24, "bio": "Travel lover"}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_scan_success_decrements_limit(mocker, free_user, sample_image_bytes):
    """A free user with remaining scans gets openers and their limit is decremented."""
    mocker.patch("app.services.scan.validate_image")
    mocker.patch("app.services.scan.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.scan.image_to_base64", return_value="base64data")
    mocker.patch(
        "app.services.scan.AIService.extract_profile_from_image",
        return_value=FAKE_PROFILE,
    )
    mocker.patch(
        "app.services.scan.AIService.generate_openers",
        return_value=FAKE_OPENERS,
    )
    mock_decrement = mocker.patch("app.services.scan.UserRepository.decrement_scan_limit")

    result = await ScanService.process(free_user, sample_image_bytes, count=2)

    assert result == FAKE_OPENERS
    mock_decrement.assert_called_once_with(free_user["id"])


@pytest.mark.asyncio
async def test_scan_raises_limit_exceeded_for_exhausted_free_user(
    mocker, exhausted_user, sample_image_bytes
):
    """A free user with 0 remaining scans receives LimitExceededError."""
    # No AI or image mocks needed — error is raised before those calls
    with pytest.raises(LimitExceededError):
        await ScanService.process(exhausted_user, sample_image_bytes)


@pytest.mark.asyncio
async def test_scan_premium_user_skips_limit_check_and_no_decrement(
    mocker, premium_user, sample_image_bytes
):
    """A premium user with 0 free scans still gets openers; counter not decremented."""
    mocker.patch("app.services.scan.validate_image")
    mocker.patch("app.services.scan.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.scan.image_to_base64", return_value="base64data")
    mocker.patch(
        "app.services.scan.AIService.extract_profile_from_image",
        return_value=FAKE_PROFILE,
    )
    mocker.patch(
        "app.services.scan.AIService.generate_openers",
        return_value=FAKE_OPENERS,
    )
    mock_decrement = mocker.patch("app.services.scan.UserRepository.decrement_scan_limit")

    result = await ScanService.process(premium_user, sample_image_bytes, count=2)

    assert result == FAKE_OPENERS
    mock_decrement.assert_not_called()


@pytest.mark.asyncio
async def test_scan_calls_ai_with_user_context(mocker, free_user, sample_image_bytes):
    """AIService.extract_profile_from_image is called with user context dict."""
    mocker.patch("app.services.scan.validate_image")
    mocker.patch("app.services.scan.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.scan.image_to_base64", return_value="b64")
    mocker.patch("app.services.scan.UserRepository.decrement_scan_limit")

    mock_extract = mocker.patch(
        "app.services.scan.AIService.extract_profile_from_image",
        return_value=FAKE_PROFILE,
    )
    mock_openers = mocker.patch(
        "app.services.scan.AIService.generate_openers",
        return_value=FAKE_OPENERS,
    )

    await ScanService.process(free_user, sample_image_bytes, count=3)

    mock_extract.assert_called_once()
    call_args = mock_extract.call_args
    # Second positional arg is user_context
    user_context = call_args[0][1]
    assert user_context["goal"] == free_user["goal"]
    assert user_context["platform"] == free_user["platform"]

    mock_openers.assert_called_once()
    assert mock_openers.call_args[1].get("count") == 3 or mock_openers.call_args[0][2] == 3
