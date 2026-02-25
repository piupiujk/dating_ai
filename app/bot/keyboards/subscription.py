from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.config import get_settings


def subscribe_keyboard() -> InlineKeyboardMarkup:
    """Return inline keyboard with the 'Subscribe' button."""
    settings = get_settings()
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"Оформить за {settings.subscription_price_stars} Stars",
                    callback_data="subscribe_pay",
                )
            ]
        ]
    )
