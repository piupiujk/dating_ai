from __future__ import annotations

from typing import Any

from aiogram.filters import BaseFilter
from aiogram.types import Message

from app.db.repositories import UserRepository


class OnboardingCompleteFilter(BaseFilter):
    """Passes only when the user has completed onboarding.

    If the user is not found or onboarding_completed is False, sends a hint
    and returns False so the handler is not called.
    """

    async def __call__(self, message: Message, **data: Any) -> bool:  # type: ignore[override]
        user = data.get("user") or UserRepository.get_by_id(message.from_user.id)
        if user and user.get("onboarding_completed"):
            return True
        await message.answer(
            "Сначала пройдите небольшой опрос — введите /start, чтобы начать."
        )
        return False
