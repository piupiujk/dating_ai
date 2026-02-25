from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.bot.filters.onboarding import OnboardingCompleteFilter
from app.bot.keyboards.contacts import confirm_clear_keyboard, contacts_list_keyboard
from app.core.exceptions import ContactNotFoundError
from app.db.repositories import MessageRepository
from app.services.contact import ContactService

router = Router(name="contacts")


def _enrich_with_message_count(contacts: list[dict]) -> list[dict]:
    """Add message_count field to each contact dict."""
    enriched = []
    for contact in contacts:
        messages = MessageRepository.get_history_by_contact(contact["id"], limit=1000)
        enriched.append({**contact, "message_count": len(messages)})
    return enriched


def _format_last_activity(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except Exception:
        return iso[:10]


@router.message(Command("contacts"), OnboardingCompleteFilter())
async def cmd_contacts(message: Message, user: dict) -> None:
    """Show list of user contacts with last_activity and message count."""
    contacts = ContactService.list_contacts(user["id"])
    if not contacts:
        await message.answer(
            "У вас пока нет переписок.\n\n"
            "Используйте /chat, чтобы начать анализ переписки с новым собеседником."
        )
        return

    enriched = _enrich_with_message_count(contacts)

    lines = ["<b>Ваши контакты:</b>\n"]
    for c in enriched:
        name = c.get("name", "?")
        date = _format_last_activity(c.get("last_activity"))
        cnt = c.get("message_count", 0)
        lines.append(f"• <b>{name}</b> — {date} ({cnt} сообщ.)")

    await message.answer(
        "\n".join(lines),
        parse_mode="HTML",
        reply_markup=contacts_list_keyboard(enriched),
    )


@router.callback_query(F.data.startswith("contact_info:"))
async def callback_contact_info(callback: CallbackQuery, user: dict) -> None:
    """Show contact details with message count on inline button tap."""
    name = callback.data.split(":", 1)[1]
    contact = next(
        (c for c in ContactService.list_contacts(user["id"]) if c.get("name") == name),
        None,
    )
    if not contact:
        await callback.answer("Контакт не найден.", show_alert=True)
        return

    messages = MessageRepository.get_history_by_contact(contact["id"], limit=1000)
    date = _format_last_activity(contact.get("last_activity"))
    await callback.answer(
        f"{name}: {len(messages)} сообщ., последняя активность {date}",
        show_alert=True,
    )


@router.message(Command("clear"), OnboardingCompleteFilter())
async def cmd_clear(message: Message, user: dict) -> None:
    """Ask for confirmation before clearing contact history."""
    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].strip():
        await message.answer(
            "Укажите имя контакта: <b>/clear Имя</b>",
            parse_mode="HTML",
        )
        return

    name = args[1].strip()

    # Check contact exists before asking confirmation
    contacts = ContactService.list_contacts(user["id"])
    if not any(c.get("name", "").lower() == name.lower() for c in contacts):
        await message.answer(
            f"Контакт <b>{name}</b> не найден.\n\n"
            "Проверьте список контактов: /contacts",
            parse_mode="HTML",
        )
        return

    await message.answer(
        f"Удалить историю переписки с <b>{name}</b>?",
        parse_mode="HTML",
        reply_markup=confirm_clear_keyboard(name),
    )


@router.callback_query(F.data.startswith("clear_confirm:"))
async def callback_clear_confirm(callback: CallbackQuery, user: dict) -> None:
    """Execute history clear after confirmation."""
    name = callback.data.split(":", 1)[1]
    await callback.answer()
    try:
        ContactService.clear_contact(user["id"], name)
        await callback.message.edit_text(
            f"История переписки с <b>{name}</b> очищена.",
            parse_mode="HTML",
        )
    except ContactNotFoundError:
        await callback.message.edit_text(
            f"Контакт <b>{name}</b> не найден.",
            parse_mode="HTML",
        )


@router.callback_query(F.data == "clear_cancel")
async def callback_clear_cancel(callback: CallbackQuery) -> None:
    """Cancel the clear operation."""
    await callback.answer()
    await callback.message.edit_text("Отменено.")
