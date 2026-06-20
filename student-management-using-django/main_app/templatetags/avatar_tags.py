"""Template helpers for displaying user avatars.

If a user uploaded a real profile picture we show it; otherwise we fall back
to a gender-based illustrated avatar (man for Male, woman for Female).
"""

from django import template
from django.templatetags.static import static

register = template.Library()

# Placeholder values that mean "no real picture was uploaded".
_PLACEHOLDERS = {"", "media/default.png", "/media/default.png", "default.png"}


@register.simple_tag
def avatar_url(user):
    """Return the best avatar URL for a CustomUser.

    - A genuine uploaded picture is used as-is.
    - Otherwise a gender-based default SVG is returned
      ('F' -> female illustration, anything else -> male illustration).
    """
    pic = (getattr(user, "profile_pic", "") or "")
    pic = str(pic).strip()
    if pic and pic not in _PLACEHOLDERS:
        return pic

    gender = (getattr(user, "gender", "") or "").upper()
    if gender == "F":
        return static("img/avatar_female.svg")
    return static("img/avatar_male.svg")
