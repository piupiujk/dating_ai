from __future__ import annotations

import io

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.filters.onboarding import OnboardingCompleteFilter
from app.bot.keyboards.chat import (
    chat_contacts_keyboard,
    chat_limit_keyboard,
    chat_style_keyboard,
)
from app.bot.states.chat import ChatStates
from app.core.exceptions import ImageProcessingError, LimitExceededError
from app.services.chat import ChatService
from app.services.contact import ContactService
from app.utils.text import format_variants

router = Router(name="chat")

# Cache last image per user for style re-generation
_last_image: dict[int, bytes] = {}
_last_contact: dict[int, str] = {}


@router.message(Command("chat"), OnboardingCompleteFilter())
async def cmd_chat(message: Message, state: FSMContext, user: dict) -> None:
    """Start /chat FSM — show existing contacts or ask for a name."""
    await state.clear()
    contacts = ContactService.list_contacts(user["id"])
    if contacts:
        await message.answer(
            "Выберите контакт из списка или введите новое имя:",
            reply_markup=chat_contacts_keyboard(contacts),
        )
    else:
        await message.answer("Введите имя собеседника (например: <b>Анна</b>):", parse_mode="HTML")
    await state.set_state(ChatStates.waiting_contact_name)


@router.callback_query(F.data.startswith("chat_contact:"), ChatStates.waiting_contact_name)
async def callback_select_contact(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle contact selection from inline list."""
    name = callback.data.split(":", 1)[1]
    await callback.answer()
    await state.update_data(contact_name=name)
    await state.set_state(ChatStates.waiting_screenshot)
    await callback.message.answer(
        f"Отлично! Контакт <b>{name}</b> выбран. Теперь отправьте скриншот переписки. 📸",
        parse_mode="HTML",
    )


@router.message(ChatStates.waiting_contact_name, F.text)
async def handle_contact_name(message: Message, state: FSMContext) -> None:
    """Accept typed contact name and ask for screenshot."""
    name = message.text.strip()
    if not name:
        await message.answer("Имя не может быть пустым. Попробуйте ещё раз.")
        return
    if len(name) > 255:
        await message.answer("Имя слишком длинное. Максимум — 255 символов.")
        return
    await state.update_data(contact_name=name)
    await state.set_state(ChatStates.waiting_screenshot)
    await message.answer(
        f"Отлично! Контакт <b>{name}</b> выбран. Теперь отправьте скриншот переписки. 📸",
        parse_mode="HTML",
    )


@router.message(ChatStates.waiting_screenshot, F.photo, OnboardingCompleteFilter())
async def handle_chat_photo(message: Message, state: FSMContext, user: dict) -> None:
    """Process screenshot in the chat FSM."""
    data = await state.get_data()
    contact_name = data.get("contact_name", "")
    await state.clear()

    await message.answer("Анализирую переписку... ⏳")
    await message.bot.send_chat_action(message.chat.id, "typing")

    photo = message.photo[-1]
    file = await message.bot.get_file(photo.file_id)
    buf = io.BytesIO()
    await message.bot.download_file(file.file_path, destination=buf)
    image_bytes = buf.getvalue()

    await _run_chat(message, user, contact_name, image_bytes)


@router.message(ChatStates.waiting_screenshot)
async def handle_wrong_input_in_chat(message: Message) -> None:
    """Reject non-photo input while waiting for screenshot."""
    await message.answer(
        "Пожалуйста, отправьте <b>фото</b> (скриншот переписки). 🖼",
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("chat_style:"))
async def callback_chat_style(callback: CallbackQuery, user: dict) -> None:
    """Regenerate replies with a specific communication style."""
    style_key = callback.data.split(":", 1)[1]
    style_map = {
        "playful": "игривый",
        "serious": "серьёзный",
        "question": "вопрос",
    }
    style_label = style_map.get(style_key, style_key)

    await callback.answer(f"Стиль: {style_label}")

    user_id = callback.from_user.id
    image_bytes = _last_image.get(user_id)
    contact_name = _last_contact.get(user_id)

    if not image_bytes or not contact_name:
        await callback.message.answer(
            "Нет сохранённого скриншота. Начните /chat заново."
        )
        return

    await callback.message.answer(f"Генерирую варианты в стиле «{style_label}»... ⏳")
    await _run_chat(
        callback.message,
        user,
        contact_name,
        image_bytes,
        style=style_label,
    )


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

async def _run_chat(
    message: Message,
    user: dict,
    contact_name: str,
    image_bytes: bytes,
    style: str | None = None,
) -> None:
    user_id = user["id"]
    try:
        replies = await ChatService.process(
            user, contact_name, image_bytes, style=style
        )
        _last_image[user_id] = image_bytes
        _last_contact[user_id] = contact_name

        is_premium = user.get("is_premium", False)
        remaining = user.get("free_chat_helps", 0)
        if not is_premium:
            remaining = max(0, remaining - 1)

        text = (
            f"💬 <b>Варианты ответа для {contact_name}:</b>\n\n"
            + format_variants(replies)
        )
        if not is_premium:
            text += f"\n\n<i>Осталось бесплатных советов: {remaining}</i>"

        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=chat_style_keyboard(),
        )
    except LimitExceededError as exc:
        await message.answer(
            f"⚠️ {exc}",
            parse_mode="HTML",
            reply_markup=chat_limit_keyboard(),
        )
    except ImageProcessingError as exc:
        await message.answer(f"❌ {exc}", parse_mode="HTML")
    except Exception:
        await message.answer(
            "Что-то пошло не так при анализе переписки. Попробуйте ещё раз позже."
        )
