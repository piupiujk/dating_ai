from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from aiogram import Bot
from aiogram.types import LabeledPrice

from app.core.config import get_settings
from app.db.repositories import PaymentRepository, UserRepository


class SubscriptionService:
    @staticmethod
    async def create_invoice(bot: Bot, user_id: int) -> None:
        """Send a Telegram Stars invoice to the user."""
        settings = get_settings()
        await bot.send_invoice(
            chat_id=user_id,
            title="Premium-подписка Dating Coach",
            description=(
                "30 дней Premium-доступа:\n"
                "• Безлимитный анализ профилей\n"
                "• Безлимитные советы по переписке\n"
                "• Неограниченное число контактов\n"
                "• Приоритетная поддержка"
            ),
            payload="premium_subscription_30d",
            currency="XTR",
            prices=[
                LabeledPrice(
                    label="Premium 30 дней",
                    amount=settings.subscription_price_stars,
                )
            ],
        )

    @staticmethod
    def activate(
        user_id: int,
        telegram_payment_id: str,
        stars_amount: int,
    ) -> dict[str, Any]:
        """Activate premium for user and record payment."""
        settings = get_settings()
        now = datetime.now(timezone.utc)
        premium_until = now + timedelta(days=settings.subscription_days)

        UserRepository.set_premium(user_id, premium_until)
        payment = PaymentRepository.create(
            user_id=user_id,
            stars_amount=stars_amount,
            subscription_months=1,
            telegram_payment_id=telegram_payment_id,
        )
        return payment
