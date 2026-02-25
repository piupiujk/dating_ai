from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.subscription import subscribe_keyboard
from app.core.config import get_settings
from app.services.subscription import SubscriptionService

router = Router(name="subscription")


@router.message(Command("subscribe"))
async def cmd_subscribe(message: Message) -> None:
    """Show Premium plan description and payment button."""
    settings = get_settings()
    text = (
        "<b>Premium-подписка Dating Coach</b>\n\n"
        "<b>Что входит в Premium:</b>\n"
        "┌ Анализ профилей — <b>безлимитно</b>\n"
        "├ Советы по переписке — <b>безлимитно</b>\n"
        "├ Контактов — <b>без ограничений</b>\n"
        "└ Приоритетная поддержка\n\n"
        "<b>Бесплатный план:</b>\n"
        "┌ Анализ профилей — 3 раза\n"
        "├ Советы по переписке — 5 раз\n"
        "└ Контактов — 1\n\n"
        f"💎 Стоимость: <b>{settings.subscription_price_stars} Stars</b> / 30 дней"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=subscribe_keyboard())


@router.callback_query(lambda c: c.data == "subscribe_pay")
async def callback_subscribe_pay(callback: CallbackQuery) -> None:
    """Trigger invoice sending when user taps the pay button."""
    await callback.answer()
    await SubscriptionService.create_invoice(callback.bot, callback.from_user.id)


@router.message(Command("status"))
async def cmd_status(message: Message, user: dict) -> None:
    """Show current subscription status and remaining free limits."""
    if user and user.get("is_premium"):
        premium_until = user.get("premium_until", "")
        # Format date nicely if possible
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(premium_until.replace("Z", "+00:00"))
            date_str = dt.strftime("%d.%m.%Y")
        except Exception:
            date_str = premium_until

        text = f"💎 <b>Premium</b> активен до <b>{date_str}</b>"
    else:
        scans = (user or {}).get("free_profile_scans", 0)
        chats = (user or {}).get("free_chat_helps", 0)
        text = (
            "📊 <b>Бесплатный план</b>\n\n"
            f"Осталось анализов профилей: <b>{scans}</b>\n"
            f"Осталось советов по переписке: <b>{chats}</b>\n\n"
            "Оформите /subscribe для безлимитного доступа."
        )
    await message.answer(text, parse_mode="HTML")
