from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def scan_result_keyboard() -> InlineKeyboardMarkup:
    """Keyboard shown after scan results — 'Generate more' button."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🔄 Сгенерировать ещё",
            callback_data="scan_regenerate",
        )
    )
    return builder.as_markup()


def scan_limit_keyboard() -> InlineKeyboardMarkup:
    """Keyboard shown when free limit is exhausted."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💎 Оформить Premium", callback_data="subscribe_pay")
    )
    return builder.as_markup()
