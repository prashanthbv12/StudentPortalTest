"""Custom password validation.

Enforces the organisation's password standard: at least 8 characters and at
least one special (non-alphanumeric) character. Wired into Django's
AUTH_PASSWORD_VALIDATORS and reused directly by the user forms (which set
passwords via set_password and would otherwise bypass the validators).
"""

import re

from django.core.exceptions import ValidationError

SPECIAL_CHARS = r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?`~]"

MIN_LENGTH = 8


def validate_password_strength(password):
    """Raise ValidationError if the password fails the standard.

    Returns the password unchanged on success so it can be used inline.
    """
    if password is None or len(password) < MIN_LENGTH:
        raise ValidationError(
            "Password must be at least {} characters long.".format(MIN_LENGTH),
            code="password_too_short",
        )
    if not re.search(SPECIAL_CHARS, password):
        raise ValidationError(
            "Password must contain at least one special character "
            "(e.g. !@#$%^&*).",
            code="password_no_special",
        )
    return password


class SpecialCharacterValidator:
    """AUTH_PASSWORD_VALIDATORS-compatible wrapper around the rule above."""

    def validate(self, password, user=None):
        validate_password_strength(password)

    def get_help_text(self):
        return (
            "Your password must be at least {} characters long and contain "
            "at least one special character.".format(MIN_LENGTH)
        )
