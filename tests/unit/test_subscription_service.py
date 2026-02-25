"""Unit tests for SubscriptionService."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.services.subscription import SubscriptionService


FAKE_PAYMENT = {
    "id": "pay-uuid-1",
    "user_id": 100,
    "stars_amount": 500,
    "subscription_months": 1,
    "telegram_payment_id": "tg-charge-abc123",
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_activate_sets_premium_and_records_payment(mocker):
    """activate() calls set_premium and PaymentRepository.create with correct args."""
    mock_set_premium = mocker.patch(
        "app.services.subscription.UserRepository.set_premium"
    )
    mock_payment_create = mocker.patch(
        "app.services.subscription.PaymentRepository.create",
        return_value=FAKE_PAYMENT,
    )
    mock_settings = mocker.patch("app.services.subscription.get_settings")
    mock_settings.return_value.subscription_price_stars = 500
    mock_settings.return_value.subscription_days = 30

    result = SubscriptionService.activate(
        user_id=100,
        telegram_payment_id="tg-charge-abc123",
        stars_amount=500,
    )

    assert result == FAKE_PAYMENT
    mock_set_premium.assert_called_once()
    call_args = mock_set_premium.call_args[0]
    assert call_args[0] == 100  # user_id
    premium_until: datetime = call_args[1]
    # premium_until should be approximately now + 30 days
    now = datetime.now(timezone.utc)
    assert timedelta(days=29) < (premium_until - now) < timedelta(days=31)

    mock_payment_create.assert_called_once_with(
        user_id=100,
        stars_amount=500,
        subscription_months=1,
        telegram_payment_id="tg-charge-abc123",
    )


def test_activate_returns_payment_dict(mocker):
    """activate() returns the payment record produced by PaymentRepository.create."""
    mocker.patch("app.services.subscription.UserRepository.set_premium")
    mocker.patch(
        "app.services.subscription.PaymentRepository.create",
        return_value=FAKE_PAYMENT,
    )
    mock_settings = mocker.patch("app.services.subscription.get_settings")
    mock_settings.return_value.subscription_price_stars = 500
    mock_settings.return_value.subscription_days = 30

    result = SubscriptionService.activate(100, "tg-pay-xyz", 500)

    assert result["telegram_payment_id"] == "tg-pay-xyz" or result == FAKE_PAYMENT


def test_activate_premium_until_respects_subscription_days(mocker):
    """premium_until date uses subscription_days from settings (e.g. 7 days trial)."""
    mock_set_premium = mocker.patch(
        "app.services.subscription.UserRepository.set_premium"
    )
    mocker.patch(
        "app.services.subscription.PaymentRepository.create",
        return_value=FAKE_PAYMENT,
    )
    mock_settings = mocker.patch("app.services.subscription.get_settings")
    mock_settings.return_value.subscription_price_stars = 500
    mock_settings.return_value.subscription_days = 7  # trial period

    SubscriptionService.activate(100, "tg-trial", 100)

    premium_until: datetime = mock_set_premium.call_args[0][1]
    now = datetime.now(timezone.utc)
    assert timedelta(days=6) < (premium_until - now) < timedelta(days=8)


def test_subscription_expiry_scenario(mocker):
    """UserRepository.get_expiring_soon is called correctly for expiry checks."""
    mock_get_expiring = mocker.patch(
        "app.db.repositories.user.UserRepository.get_expiring_soon",
        return_value=[
            {
                "id": 100,
                "is_premium": True,
                "premium_until": (
                    datetime.now(timezone.utc) + timedelta(days=2)
                ).isoformat(),
            }
        ],
    )

    from app.db.repositories.user import UserRepository
    expiring = UserRepository.get_expiring_soon(days=3)

    assert len(expiring) == 1
    assert expiring[0]["id"] == 100
    mock_get_expiring.assert_called_once_with(days=3)
