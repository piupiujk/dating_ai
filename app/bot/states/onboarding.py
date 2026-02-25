from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class OnboardingStates(StatesGroup):
    goal = State()
    gender = State()
    seeking = State()
    age = State()
    platform = State()
    style = State()
    interests = State()
