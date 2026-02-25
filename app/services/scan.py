from __future__ import annotations

from typing import Any

from app.core.constants import FREE_SCAN_LIMIT
from app.core.exceptions import ImageProcessingError, LimitExceededError
from app.db.repositories import UserRepository
from app.services.ai import AIService
from app.utils.image import compress_for_api, image_to_base64, validate_image


class ScanService:
    @staticmethod
    async def process(
        user: dict[str, Any],
        image_bytes: bytes,
        count: int = 2,
    ) -> list[str]:
        """Validate image, call AI, decrement counter, return opener variants.

        Raises:
            LimitExceededError: when free user has no scans left.
            ImageProcessingError: when image is invalid or AI fails.
        """
        is_premium = user.get("is_premium", False)
        remaining = user.get("free_profile_scans", 0)

        if not is_premium and remaining <= 0:
            raise LimitExceededError(
                f"Вы использовали все {FREE_SCAN_LIMIT} бесплатных анализа профилей. "
                "Оформите Premium-подписку командой /subscribe для безлимитного доступа."
            )

        validate_image(image_bytes)
        compressed = compress_for_api(image_bytes)
        b64 = image_to_base64(compressed)

        user_context: dict[str, Any] = {
            "goal": user.get("goal"),
            "gender": user.get("gender"),
            "seeking": user.get("seeking"),
            "age": user.get("age"),
            "platform": user.get("platform"),
            "communication_style": user.get("communication_style"),
            "interests": user.get("interests"),
        }

        profile_data = await AIService.extract_profile_from_image(b64, user_context)
        openers = await AIService.generate_openers(user_context, profile_data, count=count)

        if not is_premium:
            UserRepository.decrement_scan_limit(user["id"])

        return openers
