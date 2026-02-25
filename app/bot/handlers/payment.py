from __future__ import annotations

from datetime import datetime

from aiogram import Router
from aiogram.types import PreCheckoutQuery, Message

router = Router(name="payment")


@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery) -> None:
    """Always confirm pre-checkout for Telegram Stars payments."""
    await pre_checkout_query.answer(ok=True)


@router.message(lambda m: m.successful_payment is not None)
async def successful_payment_handler(message: Message) -> None:
    """Activate premium after successful Stars payment."""
    from app.services.subscription import SubscriptionService

    payment = message.successful_payment
    await SubscriptionService.activate(
        user_id=message.from_user.id,
        telegram_payment_id=payment.telegram_payment_charge_id,
        stars_amount=payment.total_amount,
    )

    from app.core.config import get_settings
    settings = get_settings()
    from datetime import timedelta, timezone
    premium_until = datetime.now(timezone.utc) + timedelta(days=settings.subscription_days)
    date_str = premium_until.strftime("%d.%m.%Y")

    await message.answer(
        f"✅ <b>Premium активирован!</b>\n\n"
        f"Подписка действует до <b>{date_str}</b>.\n"
        "Наслаждайтесь безлимитным доступом!",
        parse_mode="HTML",
    )
