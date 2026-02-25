from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from app.core.constants import FREE_CHAT_LIMIT, FREE_SCAN_LIMIT
from app.db.repositories import UserRepository


class UserMiddleware(BaseMiddleware):
    """Upsert the Telegram user on every update and inject ``data['user']``."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: User | None = data.get("event_from_user")

        if tg_user is not None:
            # Try to get existing user first to preserve counters
            existing = UserRepository.get_by_id(tg_user.id)
            if existing:
                # Only update username, preserve everything else
                user = UserRepository.upsert(
                    {
                        "id": tg_user.id,
                        "username": tg_user.username,
                        "free_profile_scans": existing["free_profile_scans"],
                        "free_chat_helps": existing["free_chat_helps"],
                        "is_premium": existing["is_premium"],
                        "premium_until": existing.get("premium_until"),
                    }
                )
            else:
                # New user — set defaults
                user = UserRepository.upsert(
                    {
                        "id": tg_user.id,
                        "username": tg_user.username,
                        "free_profile_scans": FREE_SCAN_LIMIT,
                        "free_chat_helps": FREE_CHAT_LIMIT,
                        "is_premium": False,
                    }
                )
            data["user"] = user
        else:
            data["user"] = None

        return await handler(event, data)
