import re


def format_variants(variants: list[str]) -> str:
    """Return a numbered string from *variants*.

    Example:
        ["Привет!", "Как дела?"] → "1. Привет!\n\n2. Как дела?"
    """
    return "\n\n".join(f"{i}. {v}" for i, v in enumerate(variants, start=1))


# Characters that must be escaped in MarkdownV2
_MD_SPECIAL = re.compile(r"([_*\[\]()~`>#+\-=|{}.!\\])")


def escape_markdown(text: str) -> str:
    """Escape all MarkdownV2 special characters in *text*."""
    return _MD_SPECIAL.sub(r"\\\1", text)
