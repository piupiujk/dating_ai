from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.filters.onboarding import OnboardingCompleteFilter
from app.bot.keyboards.onboarding import (
    gender_keyboard,
    goal_keyboard,
    platform_keyboard,
    seeking_keyboard,
    style_keyboard,
)
from app.bot.states.onboarding import OnboardingStates
from app.db.repositories import UserRepository

router = Router(name="profile")

_GOAL_LABELS = {
    "серьёзные_отношения": "Серьёзные отношения",
    "встречи": "Встречи",
    "общение": "Общение / дружба",
    "не_знаю": "Пока не знаю",
}
_GENDER_LABELS = {
    "мужчина": "Мужчина",
    "женщина": "Женщина",
    "другое": "Другое",
}
_SEEKING_LABELS = {
    "мужчину": "Мужчину",
    "женщину": "Женщину",
    "не_важно": "Не важно",
}
_PLATFORM_LABELS = {
    "twinby": "Twinby",
    "leonardo": "Leonardo",
    "both": "Обе",
}
_STYLE_LABELS = {
    "серьёзный": "Серьёзный",
    "игривый": "Игривый",
    "романтичный": "Романтичный",
    "смешанный": "Смешанный",
}


def _profile_text(user: dict) -> str:
    goal = _GOAL_LABELS.get(user.get("goal", ""), user.get("goal") or "—")
    gender = _GENDER_LABELS.get(user.get("gender", ""), user.get("gender") or "—")
    seeking = _SEEKING_LABELS.get(user.get("seeking", ""), user.get("seeking") or "—")
    age = user.get("age") or "—"
    platform = _PLATFORM_LABELS.get(user.get("platform", ""), user.get("platform") or "—")
    style = _STYLE_LABELS.get(user.get("communication_style", ""), user.get("communication_style") or "—")
    interests = user.get("interests") or "—"

    return (
        "<b>Твой профиль:</b>\n\n"
        f"🎯 <b>Цель:</b> {goal}\n"
        f"👤 <b>Пол:</b> {gender}\n"
        f"🔍 <b>Ищу:</b> {seeking}\n"
        f"🎂 <b>Возраст:</b> {age}\n"
        f"📱 <b>Платформа:</b> {platform}\n"
        f"💬 <b>Стиль общения:</b> {style}\n"
        f"✨ <b>Интересы:</b> {interests}"
    )


def _profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Редактировать", callback_data="profile_edit")]
        ]
    )


# ---------------------------------------------------------------------------
# /profile
# ---------------------------------------------------------------------------


@router.message(Command("profile"), OnboardingCompleteFilter())
async def cmd_profile(message: Message, user: dict) -> None:
    await message.answer(
        _profile_text(user),
        parse_mode="HTML",
        reply_markup=_profile_keyboard(),
    )


# ---------------------------------------------------------------------------
# Callback: start re-onboarding wizard
# ---------------------------------------------------------------------------


@router.callback_query(lambda c: c.data == "profile_edit")
async def profile_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OnboardingStates.goal)
    await callback.message.edit_text(
        "<b>Редактирование профиля</b>\n\n"
        "<b>Шаг 1/7.</b> Какова твоя цель на платформе?",
        parse_mode="HTML",
        reply_markup=goal_keyboard(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Re-use onboarding step handlers — finish saves updated profile
# The onboarding router handles steps 1-7 via OnboardingStates FSM.
# We override only the final step (interests) to update the existing user
# without resetting premium/counters. The onboarding handler already does
# UserRepository.upsert preserving existing counters, so no extra override
# needed here.
# ---------------------------------------------------------------------------
