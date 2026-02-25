from __future__ import annotations

from typing import Any

from app.core.constants import FREE_CONTACTS_LIMIT
from app.core.exceptions import ContactNotFoundError, LimitExceededError
from app.db.repositories import ContactRepository, MessageRepository


class ContactService:
    @staticmethod
    def resolve_or_create(
        user_id: int,
        name: str,
        is_premium: bool = False,
        platform: str | None = None,
    ) -> dict[str, Any]:
        """Find contact by name or create a new one.

        Raises LimitExceededError if free user already has FREE_CONTACTS_LIMIT contacts.
        """
        existing = ContactRepository.get_by_name(user_id, name)
        if existing:
            ContactRepository.touch(existing["id"])
            return existing

        if not is_premium:
            count = ContactRepository.count_by_user(user_id)
            if count >= FREE_CONTACTS_LIMIT:
                raise LimitExceededError(
                    f"Бесплатный план позволяет добавить не более {FREE_CONTACTS_LIMIT} контакта. "
                    "Оформите Premium-подписку командой /subscribe, чтобы добавлять неограниченное число контактов."
                )

        contact = ContactRepository.create(user_id, name, platform=platform)
        return contact

    @staticmethod
    def list_contacts(user_id: int) -> list[dict[str, Any]]:
        """Return all contacts for user sorted by last_activity desc."""
        return ContactRepository.list_by_user(user_id)

    @staticmethod
    def clear_contact(user_id: int, name: str) -> dict[str, Any]:
        """Delete all messages for the contact and touch last_activity.

        Raises ContactNotFoundError if contact does not exist.
        """
        contact = ContactRepository.get_by_name(user_id, name)
        if not contact:
            raise ContactNotFoundError(f"Контакт '{name}' не найден.")

        MessageRepository.delete_by_contact(contact["id"])
        ContactRepository.touch(contact["id"])
        return contact

    @staticmethod
    def delete_contact(user_id: int, name: str) -> None:
        """Delete contact and all its messages.

        Raises ContactNotFoundError if contact does not exist.
        """
        contact = ContactRepository.get_by_name(user_id, name)
        if not contact:
            raise ContactNotFoundError(f"Контакт '{name}' не найден.")

        MessageRepository.delete_by_contact(contact["id"])
        ContactRepository.delete(contact["id"])
