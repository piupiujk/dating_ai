from __future__ import annotations

from typing import Any

from app.core.constants import FREE_CHAT_LIMIT
from app.core.exceptions import ImageProcessingError, LimitExceededError
from app.db.repositories import MessageRepository, UserRepository
from app.services.ai import AIService
from app.services.contact import ContactService
from app.utils.image import compress_for_api, image_to_base64, validate_image


class ChatService:
    @staticmethod
    async def process(
        user: dict[str, Any],
        contact_name: str,
        image_bytes: bytes,
        count: int = 2,
        style: str | None = None,
    ) -> list[str]:
        """Extract chat from screenshot, save messages, generate reply variants.

        Raises:
            LimitExceededError: when free user has no chat helps left.
            ImageProcessingError: when image is invalid or AI fails.
        """
        is_premium = user.get("is_premium", False)
        remaining = user.get("free_chat_helps", 0)

        if not is_premium and remaining <= 0:
            raise LimitExceededError(
                f"Вы использовали все {FREE_CHAT_LIMIT} бесплатных советов по переписке. "
                "Оформите Premium-подписку командой /subscribe для безлимитного доступа."
            )

        validate_image(image_bytes)
        compressed = compress_for_api(image_bytes)
        b64 = image_to_base64(compressed)

        # Resolve or create contact
        contact = ContactService.resolve_or_create(
            user["id"],
            contact_name,
            is_premium=is_premium,
        )
        contact_id = contact["id"]

        # Extract new messages from screenshot
        new_messages = await AIService.extract_chat_from_image(b64)

        # Persist new messages
        if new_messages:
            rows = [
                {
                    "contact_id": contact_id,
                    "user_id": user["id"],
                    "role": m.get("role", "match"),
                    "content": m.get("content", ""),
                }
                for m in new_messages
            ]
            MessageRepository.add_messages(rows)

        # Load full history (up to 50 messages)
        history = MessageRepository.get_history_by_contact(contact_id, limit=50)
        history_simple = [{"role": h["role"], "content": h["content"]} for h in history]

        # Build user context, optionally overriding style
        user_context: dict[str, Any] = {
            "goal": user.get("goal"),
            "gender": user.get("gender"),
            "seeking": user.get("seeking"),
            "age": user.get("age"),
            "platform": user.get("platform"),
            "communication_style": style or user.get("communication_style"),
            "interests": user.get("interests"),
        }

        replies = await AIService.generate_replies(user_context, history_simple, count=count)

        if not is_premium:
            UserRepository.decrement_chat_limit(user["id"])

        return replies
