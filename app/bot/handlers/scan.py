from __future__ import annotations

import io

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.bot.filters.onboarding import OnboardingCompleteFilter
from app.bot.keyboards.scan import scan_limit_keyboard, scan_result_keyboard
from app.core.exceptions import ImageProcessingError, LimitExceededError
from app.services.scan import ScanService
from app.utils.text import format_variants

router = Router(name="scan")

# In-memory cache of last processed image per user for regeneration.
_last_image: dict[int, bytes] = {}


@router.message(Command("scan"), OnboardingCompleteFilter())
async def cmd_scan(message: Message) -> None:
    """Prompt the user to send a profile screenshot."""
    await message.answer(
        "Отправьте скриншот анкеты — я предложу варианты первого сообщения. 📸"
    )


@router.message(F.photo, OnboardingCompleteFilter())
async def handle_photo(message: Message, user: dict) -> None:
    """Process a photo sent by the user as a profile scan."""
    await message.answer("Анализирую профиль... ⏳")
    await message.bot.send_chat_action(message.chat.id, "typing")

    photo = message.photo[-1]
    file = await message.bot.get_file(photo.file_id)
    buf = io.BytesIO()
    await message.bot.download_file(file.file_path, destination=buf)
    image_bytes = buf.getvalue()

    await _run_scan(message, user, image_bytes)


@router.message(F.document, OnboardingCompleteFilter())
async def handle_document(message: Message) -> None:
    """Reject documents — ask user to send as photo."""
    await message.answer(
        "Пожалуйста, отправьте <b>фото</b> (скриншот анкеты), а не файл. 🖼",
        parse_mode="HTML",
    )


@router.callback_query(F.data == "scan_regenerate")
async def callback_regenerate(callback: CallbackQuery, user: dict) -> None:
    """Regenerate openers for the last scanned image."""
    await callback.answer()
    user_id = callback.from_user.id
    image_bytes = _last_image.get(user_id)
    if not image_bytes:
        await callback.message.answer(
            "Изображение не найдено. Пожалуйста, отправьте новое фото анкеты."
        )
        return
    await callback.message.answer("Генерирую новые варианты... ⏳")
    await _run_scan(callback.message, user, image_bytes)


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

async def _run_scan(message: Message, user: dict, image_bytes: bytes) -> None:
    user_id = user["id"]
    try:
        openers = await ScanService.process(user, image_bytes)
        _last_image[user_id] = image_bytes

        is_premium = user.get("is_premium", False)
        remaining = user.get("free_profile_scans", 0)
        if not is_premium:
            remaining = max(0, remaining - 1)

        text = "🎯 <b>Варианты первого сообщения:</b>\n\n" + format_variants(openers)
        if not is_premium:
            text += f"\n\n<i>Осталось бесплатных анализов: {remaining}</i>"

        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=scan_result_keyboard(),
        )
    except LimitExceededError as exc:
        await message.answer(
            f"⚠️ {exc}",
            parse_mode="HTML",
            reply_markup=scan_limit_keyboard(),
        )
    except ImageProcessingError as exc:
        await message.answer(f"❌ {exc}", parse_mode="HTML")
    except Exception:
        await message.answer(
            "Что-то пошло не так при анализе. Попробуйте ещё раз позже."
        )
