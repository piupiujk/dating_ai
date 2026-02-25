from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.db.client import get_client


class ContactRepository:
    @staticmethod
    def list_by_user(user_id: int) -> list[dict[str, Any]]:
        result = (
            get_client()
            .table("contacts")
            .select("*")
            .eq("user_id", user_id)
            .order("last_activity", desc=True)
            .execute()
        )
        return result.data

    @staticmethod
    def get_by_name(user_id: int, name: str) -> dict[str, Any] | None:
        result = (
            get_client()
            .table("contacts")
            .select("*")
            .eq("user_id", user_id)
            .ilike("name", name)
            .limit(1)
            .execute()
        )
        data = result.data
        return data[0] if data else None

    @staticmethod
    def create(user_id: int, name: str, platform: str | None = None) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        row: dict[str, Any] = {
            "user_id": user_id,
            "name": name,
            "created_at": now,
            "last_activity": now,
        }
        if platform is not None:
            row["platform"] = platform
        result = get_client().table("contacts").insert(row).execute()
        return result.data[0]

    @staticmethod
    def delete(contact_id: str) -> None:
        get_client().table("contacts").delete().eq("id", contact_id).execute()

    @staticmethod
    def count_by_user(user_id: int) -> int:
        result = (
            get_client()
            .table("contacts")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .execute()
        )
        return result.count or 0

    @staticmethod
    def touch(contact_id: str) -> None:
        """Update last_activity to now."""
        get_client().table("contacts").update(
            {"last_activity": datetime.now(timezone.utc).isoformat()}
        ).eq("id", contact_id).execute()
