from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.exceptions import ImageProcessingError, LimitExceededError

logger = logging.getLogger(__name__)

router = Router(name="common")

HELP_TEXT = (
    "<b>Dating Coach Bot — список команд:</b>\n\n"
    "/start — начать работу / регистрация\n"
    "/help — показать это сообщение\n"
    "/profile — просмотр и редактирование профиля\n"
    "/scan — анализ фото анкеты и варианты первого сообщения\n"
    "/chat — советы по переписке на основе скриншота\n"
    "/contacts — список сохранённых контактов\n"
    "/subscribe — оформить Premium-подписку\n"
    "/status — статус текущей подписки\n"
    "/cancel — отмена текущего действия\n\n"
    "По любым вопросам пишите нам."
)


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(HELP_TEXT, parse_mode="HTML")


@router.message(Command("cancel"))
async def cancel_handler(message: Message) -> None:
    await message.answer("Действие отменено. Выберите команду из меню или напишите /help.")


@router.message()
async def fallback_handler(message: Message) -> None:
    await message.answer(
        "Я не понял эту команду. Напишите /help, чтобы увидеть список доступных команд.",
    )


async def handle_error(message: Message, exc: Exception) -> None:
    """Send a user-friendly error message for known exceptions."""
    if isinstance(exc, LimitExceededError):
        await message.answer(
            "Вы исчерпали лимит бесплатных запросов. "
            "Оформите Premium-подписку командой /subscribe."
        )
    elif isinstance(exc, ImageProcessingError):
        await message.answer(
            "Не удалось обработать изображение. "
            "Убедитесь, что это JPEG или PNG файл размером до 20 МБ, и попробуйте снова."
        )
    else:
        logger.exception("Unhandled error for user %s", message.from_user and message.from_user.id)
        await message.answer("Произошла ошибка. Попробуйте позже.")
