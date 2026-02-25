from app.bot.handlers.common import router as common_router
from app.bot.handlers.onboarding import router as onboarding_router
from app.bot.handlers.scan import router as scan_router
from app.bot.handlers.chat import router as chat_router
from app.bot.handlers.contacts import router as contacts_router
from app.bot.handlers.profile import router as profile_router
from app.bot.handlers.subscription import router as subscription_router
from app.bot.handlers.payment import router as payment_router

__all__ = [
    "common_router",
    "onboarding_router",
    "scan_router",
    "chat_router",
    "contacts_router",
    "profile_router",
    "subscription_router",
    "payment_router",
]
