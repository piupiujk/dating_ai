from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class ChatStates(StatesGroup):
    waiting_contact_name = State()
    waiting_screenshot = State()
