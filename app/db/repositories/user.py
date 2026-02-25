from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Any

from app.db.client import get_client


class UserRepository:
    @staticmethod
    def get_by_id(user_id: int) -> dict[str, Any] | None:
        result = (
            get_client()
            .table("users")
            .select("*")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
        data = result.data
        return data[0] if data else None

    @staticmethod
    def upsert(data: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a user row. Always refreshes updated_at."""
        data = {**data, "updated_at": datetime.now(timezone.utc).isoformat()}
        result = (
            get_client()
            .table("users")
            .upsert(data, on_conflict="id")
            .execute()
        )
        return result.data[0]

    @staticmethod
    def decrement_scan_limit(user_id: int) -> dict[str, Any]:
        client = get_client()
        user = UserRepository.get_by_id(user_id)
        new_val = max(0, (user or {}).get("free_profile_scans", 0) - 1)
        result = (
            client
            .table("users")
            .update({"free_profile_scans": new_val, "updated_at": datetime.now(timezone.utc).isoformat()})
            .eq("id", user_id)
            .execute()
        )
        return result.data[0]

    @staticmethod
    def decrement_chat_limit(user_id: int) -> dict[str, Any]:
        client = get_client()
        user = UserRepository.get_by_id(user_id)
        new_val = max(0, (user or {}).get("free_chat_helps", 0) - 1)
        result = (
            client
            .table("users")
            .update({"free_chat_helps": new_val, "updated_at": datetime.now(timezone.utc).isoformat()})
            .eq("id", user_id)
            .execute()
        )
        return result.data[0]

    @staticmethod
    def set_premium(user_id: int, until: datetime) -> dict[str, Any]:
        result = (
            get_client()
            .table("users")
            .update({
                "is_premium": True,
                "premium_until": until.isoformat(),
                "reminder_sent": False,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("id", user_id)
            .execute()
        )
        return result.data[0]

    @staticmethod
    def get_expiring_soon(days: int) -> list[dict[str, Any]]:
        """Return premium users whose subscription expires within `days` days."""
        now = datetime.now(timezone.utc)
        cutoff = (now + timedelta(days=days)).isoformat()
        result = (
            get_client()
            .table("users")
            .select("*")
            .eq("is_premium", True)
            .lte("premium_until", cutoff)
            .gte("premium_until", now.isoformat())
            .execute()
        )
        return result.data
