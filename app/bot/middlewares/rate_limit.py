from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from app.core.config import get_settings


class RateLimitMiddleware(BaseMiddleware):
    """Sliding-window rate limiter stored in-process memory.

    Blocks a user if they exceed ``rate_limit_requests`` events
    within the last ``rate_limit_window`` seconds.
    """

    def __init__(self) -> None:
        super().__init__()
        # user_id -> deque of timestamps (float)
        self._buckets: dict[int, deque[float]] = defaultdict(deque)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        settings = get_settings()
        limit = settings.rate_limit_requests
        window = settings.rate_limit_window

        from aiogram.types import User
        tg_user: User | None = data.get("event_from_user")

        if tg_user is not None:
            now = time.monotonic()
            bucket = self._buckets[tg_user.id]

            # Remove timestamps outside the sliding window
            while bucket and now - bucket[0] > window:
                bucket.popleft()

            if len(bucket) >= limit:
                # Too many requests — drop the update with a notice
                if isinstance(event, Message):
                    await event.answer(
                        f"Слишком много запросов. Пожалуйста, подождите {window} секунд."
                    )
                return None

            bucket.append(now)

        return await handler(event, data)
