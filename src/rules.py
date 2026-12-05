"""Validation at the desk boundary."""
import re


class DomainError(Exception):
    """An operator-correctable business rule failure."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def event_details(title: str, capacity: int) -> tuple[str, int]:
    title = title.strip()
    if not 1 <= len(title) <= 80 or not title.isprintable():
        raise DomainError("INVALID_TITLE", "Use a printable title of 1 to 80 characters.")
    if type(capacity) is not int or not 1 <= capacity <= 1000:
        raise DomainError("INVALID_CAPACITY", "Capacity must be an integer from 1 to 1000.")
    return title, capacity


def holder_code(value: str) -> str:
    if not re.fullmatch(r"H-[0-9]{4}", value):
        raise DomainError("INVALID_HOLDER", "Use H- followed by four ASCII digits.")
    return value
