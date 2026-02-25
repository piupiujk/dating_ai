from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.onboarding import (
    gender_keyboard,
    goal_keyboard,
    platform_keyboard,
    seeking_keyboard,
    style_keyboard,
)
from app.bot.states.onboarding import OnboardingStates
from app.db.repositories import UserRepository

router = Router(name="onboarding")


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, user: dict) -> None:
    if user.get("onboarding_completed"):
        await message.answer(
            f"Привет, {message.from_user.first_name}! Онбординг уже пройден.\n"
            "Используй /scan, /chat, /contacts или /profile."
        )
        return

    await state.set_state(OnboardingStates.goal)
    await message.answer(
        "Привет! Я — AI-помощник для знакомств 💬\n\n"
        "Отвечу на несколько вопросов, чтобы давать тебе персональные советы.\n\n"
        "<b>Шаг 1/7.</b> Какова твоя цель на платформе?",
        parse_mode="HTML",
        reply_markup=goal_keyboard(),
    )


# ---------------------------------------------------------------------------
# Step 1 — Goal
# ---------------------------------------------------------------------------


@router.callback_query(OnboardingStates.goal, F.data.startswith("ob_goal:"))
async def step_goal(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]
    await state.update_data(goal=value)
    await state.set_state(OnboardingStates.gender)
    await callback.message.edit_text(
        "<b>Шаг 2/7.</b> Ваш пол?",
        parse_mode="HTML",
        reply_markup=gender_keyboard(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 2 — Gender
# ---------------------------------------------------------------------------


@router.callback_query(OnboardingStates.gender, F.data.startswith("ob_gender:"))
async def step_gender(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]
    await state.update_data(gender=value)
    await state.set_state(OnboardingStates.seeking)
    await callback.message.edit_text(
        "<b>Шаг 3/7.</b> Кого ищете?",
        parse_mode="HTML",
        reply_markup=seeking_keyboard(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 3 — Seeking
# ---------------------------------------------------------------------------


@router.callback_query(OnboardingStates.seeking, F.data.startswith("ob_seeking:"))
async def step_seeking(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]
    await state.update_data(seeking=value)
    await state.set_state(OnboardingStates.age)
    await callback.message.edit_text(
        "<b>Шаг 4/7.</b> Сколько вам лет?\n\nВведите число от 16 до 100.",
        parse_mode="HTML",
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 4 — Age (text input)
# ---------------------------------------------------------------------------


@router.message(OnboardingStates.age)
async def step_age(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit() or not (16 <= int(text) <= 100):
        await message.answer("Пожалуйста, введите целое число от 16 до 100.")
        return

    await state.update_data(age=int(text))
    await state.set_state(OnboardingStates.platform)
    await message.answer(
        "<b>Шаг 5/7.</b> Какую платформу вы используете?",
        parse_mode="HTML",
        reply_markup=platform_keyboard(),
    )


# ---------------------------------------------------------------------------
# Step 5 — Platform
# ---------------------------------------------------------------------------


@router.callback_query(OnboardingStates.platform, F.data.startswith("ob_platform:"))
async def step_platform(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]
    await state.update_data(platform=value)
    await state.set_state(OnboardingStates.style)
    await callback.message.edit_text(
        "<b>Шаг 6/7.</b> Какой стиль общения вам ближе?",
        parse_mode="HTML",
        reply_markup=style_keyboard(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 6 — Communication style
# ---------------------------------------------------------------------------


@router.callback_query(OnboardingStates.style, F.data.startswith("ob_style:"))
async def step_style(callback: CallbackQuery, state: FSMContext) -> None:
    value = callback.data.split(":", 1)[1]
    await state.update_data(style=value)
    await state.set_state(OnboardingStates.interests)
    await callback.message.edit_text(
        "<b>Шаг 7/7.</b> Расскажите немного о своих интересах и хобби.\n\n"
        "Максимум 500 символов.",
        parse_mode="HTML",
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 7 — Interests (text input)
# ---------------------------------------------------------------------------


@router.message(OnboardingStates.interests)
async def step_interests(message: Message, state: FSMContext, user: dict) -> None:
    text = (message.text or "").strip()
    if len(text) > 500:
        await message.answer(
            "Слишком длинный текст. Пожалуйста, уложитесь в 500 символов."
        )
        return

    fsm_data = await state.get_data()
    await state.clear()

    UserRepository.upsert(
        {
            "id": message.from_user.id,
            "username": user.get("username"),
            "free_profile_scans": user.get("free_profile_scans"),
            "free_chat_helps": user.get("free_chat_helps"),
            "is_premium": user.get("is_premium", False),
            "premium_until": user.get("premium_until"),
            "onboarding_completed": True,
            "goal": fsm_data.get("goal"),
            "gender": fsm_data.get("gender"),
            "seeking": fsm_data.get("seeking"),
            "age": fsm_data.get("age"),
            "platform": fsm_data.get("platform"),
            "communication_style": fsm_data.get("style"),
            "interests": text,
        }
    )

    await message.answer(
        "Отлично! Анкета заполнена 🎉\n\n"
        "Теперь ты можешь:\n"
        "• /scan — анализировать профили\n"
        "• /chat — получать подсказки для переписки\n"
        "• /contacts — управлять контактами\n"
        "• /profile — посмотреть свой профиль\n"
        "• /subscribe — оформить Premium"
    )
