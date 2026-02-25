from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.db.client import get_client


class MessageRepository:
    @staticmethod
    def add_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Bulk-insert a list of message dicts.

        Each dict must contain: contact_id, user_id, role, content.
        created_at is set automatically if absent.
        """
        now = datetime.now(timezone.utc).isoformat()
        rows = [
            {**msg, "created_at": msg.get("created_at", now)}
            for msg in messages
        ]
        result = get_client().table("messages").insert(rows).execute()
        return result.data

    @staticmethod
    def get_history_by_contact(
        contact_id: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Return messages for a contact ordered oldest-first."""
        result = (
            get_client()
            .table("messages")
            .select("*")
            .eq("contact_id", contact_id)
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        return result.data

    @staticmethod
    def delete_by_contact(contact_id: str) -> None:
        """Delete all messages for a contact (used by /clear command)."""
        get_client().table("messages").delete().eq("contact_id", contact_id).execute()
