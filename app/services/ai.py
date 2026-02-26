from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.exceptions import ImageProcessingError

_TIMEOUT = 60.0
_BASE_URL = "https://openrouter.ai/api/v1"
_MAX_RETRIES = 4
_RETRY_DELAYS = [5, 10, 20, 40]


def _extract_json(text: str) -> dict:
    """Extract JSON from model response, handling markdown code blocks."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass
    return {}


async def _chat_with_retry(**kwargs: Any) -> Any:
    """Call chat completions with automatic retry on rate limit (429)."""
    last_exc: Exception | None = None
    for attempt in range(_MAX_RETRIES + 1):
        try:
            return await _client().chat.completions.create(**kwargs)
        except Exception as exc:
            if "429" in str(exc):
                last_exc = exc
                if attempt < _MAX_RETRIES:
                    await asyncio.sleep(_RETRY_DELAYS[attempt])
                    continue
            raise
    raise last_exc  # type: ignore[misc]


def _client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=get_settings().open_router,
        base_url=_BASE_URL,
        timeout=_TIMEOUT,
    )


def _model() -> str:
    return get_settings().openrouter_model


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
        """Analyse a dating profile screenshot and extract key info."""
        instruction = (
            "Ты — помощник для анализа профилей на сайтах знакомств. "
            "Отвечай строго на русском языке. "
            "По скриншоту профиля извлеки: имя, возраст (если указан), "
            "интересы и краткое описание человека. "
            "Отвечай ТОЛЬКО в формате JSON с ключами: name, age, interests, description. "
            "Если поле не найдено — верни null.\n\n"
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            "Проанализируй профиль на скриншоте."
        )
        try:
            response = await _chat_with_retry(
                model=_model(),
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": instruction},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                },
                            },
                        ],
                    },
                ],
            )
            return _extract_json(response.choices[0].message.content or "{}")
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
        """Generate opening messages tailored to the user and target profile."""
        profile_text = (
            f"Имя: {profile_data.get('name', 'неизвестно')}\n"
            f"Возраст: {profile_data.get('age', 'неизвестно')}\n"
            f"Интересы: {profile_data.get('interests', 'неизвестно')}\n"
            f"Описание: {profile_data.get('description', 'неизвестно')}"
        )
        user_prompt = (
            "Ты — опытный коуч по знакомствам. Отвечай строго на русском языке. "
            "Сгенерируй несколько вариантов первого сообщения для знакомства. "
            "Каждый вариант — отдельная строка, без нумерации и лишних пояснений.\n\n"
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            f"Профиль собеседника:\n{profile_text}\n\n"
            f"Напиши ровно {count} варианта первого сообщения."
        )
        try:
            response = await _chat_with_retry(
                model=_model(),
                messages=[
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
        """Parse a chat screenshot into a list of {role, content} dicts."""
        instruction = (
            "Ты — помощник, который умеет читать скриншоты переписок. "
            "Отвечай строго на русском языке. "
            "Разбери переписку на скриншоте и верни JSON с ключом 'messages' — "
            "массив объектов с полями role ('user' или 'match') и content (текст сообщения). "
            "'user' — это владелец телефона/правая сторона, 'match' — собеседник.\n\n"
            "Разбери переписку. Верни JSON с ключом 'messages'."
        )
        try:
            response = await _chat_with_retry(
                model=_model(),
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": instruction},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}",
                                },
                            },
                        ],
                    },
                ],
            )
            data = _extract_json(response.choices[0].message.content or "{}")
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
        """Generate reply suggestions based on chat history."""
        history_text = "\n".join(
            f"{'Я' if m.get('role') == 'user' else 'Собеседник'}: {m.get('content', '')}"
            for m in history
        )
        user_prompt = (
            "Ты — опытный коуч по знакомствам. Отвечай строго на русском языке. "
            "Предложи несколько вариантов ответного сообщения для продолжения переписки. "
            "Каждый вариант — отдельная строка, без нумерации и лишних пояснений.\n\n"
            f"Контекст пользователя:\n{_user_context_text(user_context)}\n\n"
            f"История переписки:\n{history_text}\n\n"
            f"Напиши ровно {count} варианта следующего сообщения."
        )
        try:
            response = await _chat_with_retry(
                model=_model(),
                messages=[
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
