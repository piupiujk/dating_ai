from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.enums import Goal, Gender, Seeking, Platform, CommunicationStyle


def goal_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Серьёзные отношения", callback_data=f"ob_goal:{Goal.SERIOUS.value}")],
            [InlineKeyboardButton(text="Встречи / флирт", callback_data=f"ob_goal:{Goal.DATES.value}")],
            [InlineKeyboardButton(text="Общение / дружба", callback_data=f"ob_goal:{Goal.FRIENDSHIP.value}")],
            [InlineKeyboardButton(text="Ещё не решил(а)", callback_data=f"ob_goal:{Goal.UNKNOWN.value}")],
        ]
    )


def gender_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Мужчина", callback_data=f"ob_gender:{Gender.MALE.value}")],
            [InlineKeyboardButton(text="Женщина", callback_data=f"ob_gender:{Gender.FEMALE.value}")],
            [InlineKeyboardButton(text="Другое", callback_data=f"ob_gender:{Gender.OTHER.value}")],
        ]
    )


def seeking_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Мужчину", callback_data=f"ob_seeking:{Seeking.MALE.value}")],
            [InlineKeyboardButton(text="Женщину", callback_data=f"ob_seeking:{Seeking.FEMALE.value}")],
            [InlineKeyboardButton(text="Не важно", callback_data=f"ob_seeking:{Seeking.ANY.value}")],
        ]
    )


def platform_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Twinby", callback_data=f"ob_platform:{Platform.TWINBY.value}")],
            [InlineKeyboardButton(text="Leonardo", callback_data=f"ob_platform:{Platform.LEONARDO.value}")],
            [InlineKeyboardButton(text="Обе платформы", callback_data=f"ob_platform:{Platform.BOTH.value}")],
        ]
    )


def style_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Серьёзный", callback_data=f"ob_style:{CommunicationStyle.SERIOUS.value}")],
            [InlineKeyboardButton(text="Игривый", callback_data=f"ob_style:{CommunicationStyle.PLAYFUL.value}")],
            [InlineKeyboardButton(text="Романтичный", callback_data=f"ob_style:{CommunicationStyle.ROMANTIC.value}")],
            [InlineKeyboardButton(text="Смешанный", callback_data=f"ob_style:{CommunicationStyle.MIXED.value}")],
        ]
    )
