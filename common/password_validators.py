from typing import Any, Optional
import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class StrongPasswordValidator:
    """Enforce stronger complexity than Django defaults.

    Rules:
    - Min length 12
    - Must include: upper, lower, digit, special
    - Must not contain 3+ consecutive identical chars
    """

    def __init__(self, min_length: int = 12) -> None:
        self.min_length = int(min_length)

    def validate(self, password: str, user: Optional[Any] = None) -> None:
        errors: list[str] = []
        if len(password or "") < self.min_length:
            errors.append(_(f"Password must be at least {self.min_length} characters long."))

        if not re.search(r"[A-Z]", password or ""):
            errors.append(_("Password must include at least one uppercase letter."))
        if not re.search(r"[a-z]", password or ""):
            errors.append(_("Password must include at least one lowercase letter."))
        if not re.search(r"\d", password or ""):
            errors.append(_("Password must include at least one digit."))
        if not re.search(r"[^\w\s]", password or ""):
            errors.append(_("Password must include at least one special character."))

        if re.search(r"(.)\1\1", password or ""):
            errors.append(_("Password must not contain repeated characters 3 or more times in a row."))

        if errors:
            raise ValidationError(errors)

    def get_help_text(self) -> str:
        return _(
            "Your password must be at least 12 characters and include upper, lower, digit, and a special character."
        )


