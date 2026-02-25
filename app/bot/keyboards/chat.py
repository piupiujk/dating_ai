from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def chat_style_keyboard() -> InlineKeyboardMarkup:
    """Keyboard with reply style options shown after chat analysis results."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="😏 Игривый", callback_data="chat_style:playful"),
        InlineKeyboardButton(text="🤝 Серьёзный", callback_data="chat_style:serious"),
        InlineKeyboardButton(text="❓ Вопрос", callback_data="chat_style:question"),
    )
    return builder.as_markup()


def chat_contacts_keyboard(contacts: list[dict]) -> InlineKeyboardMarkup:
    """Inline keyboard listing existing contacts for quick selection."""
    builder = InlineKeyboardBuilder()
    for contact in contacts[:8]:  # cap at 8 buttons
        name = contact.get("name", "?")
        builder.row(
            InlineKeyboardButton(
                text=name,
                callback_data=f"chat_contact:{name}",
            )
        )
    return builder.as_markup()


def chat_limit_keyboard() -> InlineKeyboardMarkup:
    """Keyboard shown when free limit is exhausted."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💎 Оформить Premium", callback_data="subscribe_pay")
    )
    return builder.as_markup()
