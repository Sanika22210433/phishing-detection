"""
Input validation utilities shared across blueprints.
"""

import re
from urllib.parse import urlparse


def validate_password_strength(password: str) -> str | None:
    """
    Return an error message if the password is too weak, else None.

    Rules
    -----
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        return "Password must be at least 8 characters long"
    if not re.search(r"[A-Z]", password):
        return "Password must contain at least one uppercase letter"
    if not re.search(r"\d", password):
        return "Password must contain at least one digit"
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-]", password):
        return "Password must contain at least one special character"
    return None


def is_valid_url(url: str) -> bool:
    """
    Return True if the string looks like a plausible URL.
    Accepts http://, https://, and bare hostnames (www.example.com).
    """
    if not url:
        return False

    # Try prepending scheme if missing
    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    try:
        result = urlparse(url)
        # Must have a netloc (domain) with at least one dot
        return bool(result.netloc) and "." in result.netloc
    except Exception:
        return False


def is_valid_email_address(email: str) -> bool:
    """Very basic email format check (use email-validator for production)."""
    pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    return bool(pattern.match(email))


def sanitise_input(text: str, max_length: int = 10_000) -> str:
    """
    Strip leading/trailing whitespace and truncate to max_length.
    Does NOT HTML-escape — the API returns JSON, not HTML.
    """
    return text.strip()[:max_length] if text else ""
