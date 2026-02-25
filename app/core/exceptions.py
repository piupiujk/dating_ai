class LimitExceededError(Exception):
    """Raised when a user has exhausted their free-tier limit."""


class NotSubscribedError(Exception):
    """Raised when a premium-only feature is accessed without an active subscription."""


class ImageProcessingError(Exception):
    """Raised when an image fails validation or processing."""


class ContactNotFoundError(Exception):
    """Raised when the requested contact does not exist."""
