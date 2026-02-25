"""Shared pytest fixtures for unit tests."""
from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Base user fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def free_user() -> dict:
    """A standard free-tier user with default limits."""
    return {
        "id": 100,
        "telegram_id": 100,
        "username": "free_user",
        "is_premium": False,
        "free_profile_scans": 3,
        "free_chat_helps": 5,
        "goal": "relationship",
        "gender": "male",
        "seeking": "female",
        "age": 28,
        "platform": "Tinder",
        "communication_style": "friendly",
        "interests": ["travel", "music"],
    }


@pytest.fixture
def premium_user() -> dict:
    """A premium user with unlimited access."""
    return {
        "id": 200,
        "telegram_id": 200,
        "username": "premium_user",
        "is_premium": True,
        "free_profile_scans": 0,
        "free_chat_helps": 0,
        "goal": "relationship",
        "gender": "female",
        "seeking": "male",
        "age": 25,
        "platform": "Bumble",
        "communication_style": "playful",
        "interests": ["art", "cooking"],
    }


@pytest.fixture
def exhausted_user() -> dict:
    """A free-tier user who has used all their limits."""
    return {
        "id": 300,
        "telegram_id": 300,
        "username": "exhausted_user",
        "is_premium": False,
        "free_profile_scans": 0,
        "free_chat_helps": 0,
        "goal": "fun",
        "gender": "male",
        "seeking": "female",
        "age": 30,
        "platform": "Tinder",
        "communication_style": "casual",
        "interests": [],
    }


@pytest.fixture
def sample_image_bytes() -> bytes:
    """Minimal valid 1×1 white JPEG bytes for use in tests that need an image.

    The actual image validation (PIL) is mocked in unit tests, so this is just
    a placeholder non-empty bytes object.
    """
    import io
    from PIL import Image

    buf = io.BytesIO()
    img = Image.new("RGB", (200, 200), color=(255, 255, 255))
    img.save(buf, format="JPEG")
    return buf.getvalue()
