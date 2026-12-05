"""Links to other modules that may not exist yet (they are built separately)."""

from urllib.parse import urlencode

from django.urls import NoReverseMatch, reverse


def optional_url(name: str, *args, **query) -> str | None:
    """``reverse(name, args)`` plus an optional query string, or None if the URL doesn't exist."""
    try:
        url = reverse(name, args=args)
    except NoReverseMatch:
        return None
    if query:
        url = f"{url}?{urlencode(query)}"
    return url
