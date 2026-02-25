"""Unit tests for ChatService."""
from __future__ import annotations

import pytest

from app.core.exceptions import LimitExceededError
from app.services.chat import ChatService


FAKE_REPLIES = ["That sounds amazing!", "Tell me more about that trip!"]
FAKE_MESSAGES = [
    {"role": "match", "content": "Hey, how are you?"},
    {"role": "user", "content": "Pretty good, you?"},
]
FAKE_CONTACT = {"id": "contact-uuid-1", "name": "Anna", "user_id": 100}
FAKE_HISTORY = [
    {"role": "match", "content": "Hey!"},
    {"role": "user", "content": "Hi there!"},
    {"role": "match", "content": "Wanna grab coffee?"},
]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_chat_with_history_generates_replies(mocker, free_user, sample_image_bytes):
    """ChatService returns AI replies when history exists and limit is available."""
    mocker.patch("app.services.chat.validate_image")
    mocker.patch("app.services.chat.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.chat.image_to_base64", return_value="b64data")
    mocker.patch(
        "app.services.chat.ContactService.resolve_or_create",
        return_value=FAKE_CONTACT,
    )
    mocker.patch(
        "app.services.chat.AIService.extract_chat_from_image",
        return_value=FAKE_MESSAGES,
    )
    mocker.patch("app.services.chat.MessageRepository.add_messages")
    mocker.patch(
        "app.services.chat.MessageRepository.get_history_by_contact",
        return_value=FAKE_HISTORY,
    )
    mocker.patch(
        "app.services.chat.AIService.generate_replies",
        return_value=FAKE_REPLIES,
    )
    mock_decrement = mocker.patch("app.services.chat.UserRepository.decrement_chat_limit")

    result = await ChatService.process(free_user, "Anna", sample_image_bytes, count=2)

    assert result == FAKE_REPLIES
    mock_decrement.assert_called_once_with(free_user["id"])


@pytest.mark.asyncio
async def test_chat_without_history_still_works(mocker, free_user, sample_image_bytes):
    """ChatService works even when the screenshot yields no new messages."""
    mocker.patch("app.services.chat.validate_image")
    mocker.patch("app.services.chat.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.chat.image_to_base64", return_value="b64data")
    mocker.patch(
        "app.services.chat.ContactService.resolve_or_create",
        return_value=FAKE_CONTACT,
    )
    mocker.patch(
        "app.services.chat.AIService.extract_chat_from_image",
        return_value=[],  # no messages extracted
    )
    mock_add = mocker.patch("app.services.chat.MessageRepository.add_messages")
    mocker.patch(
        "app.services.chat.MessageRepository.get_history_by_contact",
        return_value=[],
    )
    mocker.patch(
        "app.services.chat.AIService.generate_replies",
        return_value=FAKE_REPLIES,
    )
    mocker.patch("app.services.chat.UserRepository.decrement_chat_limit")

    result = await ChatService.process(free_user, "Anna", sample_image_bytes)

    assert result == FAKE_REPLIES
    # add_messages should NOT be called when there are no new messages
    mock_add.assert_not_called()


@pytest.mark.asyncio
async def test_chat_raises_limit_exceeded_when_exhausted(
    mocker, exhausted_user, sample_image_bytes
):
    """LimitExceededError is raised for a free user with 0 chat helps remaining."""
    with pytest.raises(LimitExceededError):
        await ChatService.process(exhausted_user, "Bob", sample_image_bytes)


@pytest.mark.asyncio
async def test_chat_limit_exceeded_when_contact_limit_reached(
    mocker, free_user, sample_image_bytes
):
    """LimitExceededError from ContactService propagates when free contact limit is hit."""
    mocker.patch("app.services.chat.validate_image")
    mocker.patch("app.services.chat.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.chat.image_to_base64", return_value="b64data")
    mocker.patch(
        "app.services.chat.ContactService.resolve_or_create",
        side_effect=LimitExceededError("Бесплатный план позволяет добавить не более 1 контакта."),
    )

    with pytest.raises(LimitExceededError, match="контакта"):
        await ChatService.process(free_user, "NewContact", sample_image_bytes)


@pytest.mark.asyncio
async def test_chat_premium_user_no_decrement(mocker, premium_user, sample_image_bytes):
    """Premium user gets replies without chat limit decrement."""
    mocker.patch("app.services.chat.validate_image")
    mocker.patch("app.services.chat.compress_for_api", return_value=sample_image_bytes)
    mocker.patch("app.services.chat.image_to_base64", return_value="b64data")
    mocker.patch(
        "app.services.chat.ContactService.resolve_or_create",
        return_value=FAKE_CONTACT,
    )
    mocker.patch(
        "app.services.chat.AIService.extract_chat_from_image",
        return_value=FAKE_MESSAGES,
    )
    mocker.patch("app.services.chat.MessageRepository.add_messages")
    mocker.patch(
        "app.services.chat.MessageRepository.get_history_by_contact",
        return_value=FAKE_HISTORY,
    )
    mocker.patch(
        "app.services.chat.AIService.generate_replies",
        return_value=FAKE_REPLIES,
    )
    mock_decrement = mocker.patch("app.services.chat.UserRepository.decrement_chat_limit")

    result = await ChatService.process(premium_user, "Anna", sample_image_bytes)

    assert result == FAKE_REPLIES
    mock_decrement.assert_not_called()
