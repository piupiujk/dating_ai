from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot

from app.core.config import get_settings
from app.db.client import get_client
from app.db.repositories import UserRepository
from app.bot.keyboards.subscription import subscribe_keyboard

logger = logging.getLogger(__name__)


async def send_subscription_reminders(bot: Bot) -> None:
    """Send reminder messages to users whose subscription expires soon."""
    settings = get_settings()
    users = UserRepository.get_expiring_soon(days=settings.subscription_reminder_days)
    if not users:
        logger.info("send_subscription_reminders: no expiring users found")
        return

    sent_count = 0
    for user in users:
        if user.get("reminder_sent"):
            continue
        user_id = user["id"]
        premium_until: str = user.get("premium_until", "")
        try:
            until_dt = datetime.fromisoformat(premium_until)
            days_left = (until_dt.replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)).days
        except (ValueError, TypeError):
            days_left = settings.subscription_reminder_days

        text = (
            f"⏳ <b>Ваша Premium-подписка истекает через {days_left} дн.</b>\n\n"
            "Продлите подписку, чтобы сохранить доступ к безлимитному анализу профилей "
            "и советам по переписке."
        )
        try:
            await bot.send_message(
                chat_id=user_id,
                text=text,
                parse_mode="HTML",
                reply_markup=subscribe_keyboard(),
            )
            # Mark reminder as sent
            get_client().table("users").update({
                "reminder_sent": True,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }).eq("id", user_id).execute()
            sent_count += 1
            logger.info("send_subscription_reminders: reminder sent to user_id=%s", user_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "send_subscription_reminders: failed to notify user_id=%s: %s",
                user_id,
                exc,
            )

    logger.info("send_subscription_reminders: sent %d reminders", sent_count)


def create_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Create and configure APScheduler. Call .start() to run it."""
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        send_subscription_reminders,
        trigger="cron",
        hour=10,
        minute=0,
        kwargs={"bot": bot},
        id="subscription_reminders",
        replace_existing=True,
    )
    return scheduler
