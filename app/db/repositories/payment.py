from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.db.client import get_client


class PaymentRepository:
    @staticmethod
    def create(
        user_id: int,
        stars_amount: int,
        subscription_months: int,
        telegram_payment_id: str | None = None,
    ) -> dict[str, Any]:
        row: dict[str, Any] = {
            "user_id": user_id,
            "stars_amount": stars_amount,
            "subscription_months": subscription_months,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if telegram_payment_id is not None:
            row["telegram_payment_id"] = telegram_payment_id
        result = get_client().table("payments").insert(row).execute()
        return result.data[0]

    @staticmethod
    def get_last_by_user(user_id: int) -> dict[str, Any] | None:
        result = (
            get_client()
            .table("payments")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        data = result.data
        return data[0] if data else None
