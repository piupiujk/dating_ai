from __future__ import annotations

from aiogram import Dispatcher

from app.bot.handlers import (
    common_router,
    onboarding_router,
    scan_router,
    chat_router,
    contacts_router,
    profile_router,
    subscription_router,
    payment_router,
)
from app.bot.middlewares import UserMiddleware, RateLimitMiddleware


def setup_dispatcher(dp: Dispatcher) -> None:
    """Register all middleware and routers on the dispatcher."""
    # Middleware registration order: user → rate_limit
    dp.update.middleware(UserMiddleware())
    dp.update.middleware(RateLimitMiddleware())

    # Domain-specific routers first, fallback (common) last
    dp.include_router(onboarding_router)
    dp.include_router(scan_router)
    dp.include_router(chat_router)
    dp.include_router(contacts_router)
    dp.include_router(profile_router)
    dp.include_router(subscription_router)
    dp.include_router(payment_router)
    # common_router contains /help, /cancel and the catch-all fallback — must be last
    dp.include_router(common_router)
