from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def contacts_list_keyboard(contacts: list[dict]) -> InlineKeyboardMarkup:
    """Inline keyboard listing contacts; each button shows message count."""
    builder = InlineKeyboardBuilder()
    for contact in contacts[:10]:
        name = contact.get("name", "?")
        msg_count = contact.get("message_count", 0)
        builder.row(
            InlineKeyboardButton(
                text=f"{name} ({msg_count} сообщ.)",
                callback_data=f"contact_info:{name}",
            )
        )
    return builder.as_markup()


def confirm_clear_keyboard(contact_name: str) -> InlineKeyboardMarkup:
    """Confirmation keyboard for /clear command."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да", callback_data=f"clear_confirm:{contact_name}"),
        InlineKeyboardButton(text="❌ Нет", callback_data="clear_cancel"),
    )
    return builder.as_markup()
