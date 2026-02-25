from __future__ import annotations

import asyncio
from typing import Any

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.exceptions import ImageProcessingError

_TIMEOUT = 30.0


def _client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=get_settings().openai_api_key, timeout=_TIMEOUT)


def _model() -> str:
    return get_settings().openai_model


def _user_context_text(user_context: dict[str, Any]) -> str:
    parts = [
        f"Цель пользователя: {user_context.get('goal', 'не указано')}",
        f"Пол: {user_context.get('gender', 'не указано')}",
        f"Ищет: {user_context.get('seeking', 'не указано')}",
        f"Возраст: {user_context.get('age', 'не указано')}",
        f"Платформа: {user_context.get('platform', 'не указано')}",
        f"Стиль общения: {user_context.get('communication_style', 'не указано')}",
        f"Интересы: {user_context.get('interests', 'не указано')}",
    ]
    return "\n".join(parts)


class AIService:
    # ------------------------------------------------------------------
    # Profile analysis from image
    # ------------------------------------------------------------------

    @staticmethod
    async def extract_profile_from_image(
        base64_image: str,
        user_context: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyse a dating profile screenshot and extract key info.

        Returns dict with keys: name, age, interests, description.
        Images are never saved to disk.
        """
        system_prompt = (
            "Ты — помощник для анализа профилей на сайтах знакомств. "
            "Отвечай строго на русском языке. "
            "По скриншоту профиля извлеки: имя, возраст (если указан), "
            "интересы и краткое описание человека. "
            "Отвечай в формате JSON с ключами: name, age, interests, description. "
            "Если поле не найдено — верни null."
        )
        user_prompt = (
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            "Проанализируй профиль на скриншоте."
        )
        try:
            response = await _client().chat.completions.create(
                model=_model(),
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                    "detail": "high",
                                },
                            },
                        ],
                    },
                ],
            )
            import json

            return json.loads(response.choices[0].message.content or "{}")
        except Exception as exc:
            raise ImageProcessingError(
                f"Не удалось проанализировать профиль: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Generate opening messages
    # ------------------------------------------------------------------

    @staticmethod
    async def generate_openers(
        user_context: dict[str, Any],
        profile_data: dict[str, Any],
        count: int = 2,
    ) -> list[str]:
        """Generate `count` opening messages tailored to the user and target profile."""
        system_prompt = (
            "Ты — опытный коуч по знакомствам. Отвечай строго на русском языке. "
            "Сгенерируй несколько вариантов первого сообщения для знакомства. "
            "Каждый вариант — отдельная строка, без нумерации и лишних пояснений."
        )
        profile_text = (
            f"Имя: {profile_data.get('name', 'неизвестно')}\n"
            f"Возраст: {profile_data.get('age', 'неизвестно')}\n"
            f"Интересы: {profile_data.get('interests', 'неизвестно')}\n"
            f"Описание: {profile_data.get('description', 'неизвестно')}"
        )
        user_prompt = (
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            f"Профиль собеседника:\n{profile_text}\n\n"
            f"Напиши ровно {count} варианта первого сообщения."
        )
        try:
            response = await _client().chat.completions.create(
                model=_model(),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            raw = response.choices[0].message.content or ""
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            return lines[:count] if lines else ["Привет! Расскажи о себе?"]
        except Exception as exc:
            raise ImageProcessingError(
                f"Не удалось сгенерировать приветствие: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Extract chat history from image
    # ------------------------------------------------------------------

    @staticmethod
    async def extract_chat_from_image(base64_image: str) -> list[dict[str, str]]:
        """Parse a chat screenshot into a list of {role, content} dicts.

        role is either 'user' or 'match'.
        Images are never saved to disk.
        """
        system_prompt = (
            "Ты — помощник, который умеет читать скриншоты переписок. "
            "Отвечай строго на русском языке. "
            "Разбери переписку на скриншоте и верни JSON-массив объектов "
            "с полями role ('user' или 'match') и content (текст сообщения). "
            "'user' — это владелец телефона/правая сторона, 'match' — собеседник."
        )
        try:
            response = await _client().chat.completions.create(
                model=_model(),
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Разбери переписку. Верни JSON с ключом 'messages' — массив объектов.",
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                    "detail": "high",
                                },
                            },
                        ],
                    },
                ],
            )
            import json

            data = json.loads(response.choices[0].message.content or "{}")
            return data.get("messages", [])
        except Exception as exc:
            raise ImageProcessingError(
                f"Не удалось разобрать переписку: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Generate reply suggestions
    # ------------------------------------------------------------------

    @staticmethod
    async def generate_replies(
        user_context: dict[str, Any],
        history: list[dict[str, str]],
        count: int = 2,
    ) -> list[str]:
        """Generate `count` reply suggestions based on chat history."""
        system_prompt = (
            "Ты — опытный коуч по знакомствам. Отвечай строго на русском языке. "
            "Предложи несколько вариантов ответного сообщения для продолжения переписки. "
            "Каждый вариант — отдельная строка, без нумерации и лишних пояснений."
        )
        history_text = "\n".join(
            f"{'Я' if m.get('role') == 'user' else 'Собеседник'}: {m.get('content', '')}"
            for m in history
        )
        user_prompt = (
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            f"История переписки:\n{history_text}\n\n"
            f"Напиши ровно {count} варианта следующего сообщения."
        )
        try:
            response = await _client().chat.completions.create(
                model=_model(),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            raw = response.choices[0].message.content or ""
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            return lines[:count] if lines else ["Интересно, расскажи подробнее?"]
        except Exception as exc:
            raise ImageProcessingError(
                f"Не удалось сгенерировать ответ: {exc}"
            ) from exc
