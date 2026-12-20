from django.conf import settings

DEFAULT_LIMIT = 5


def tag_limit() -> int:
    """The ``ACTIONS_TAG_LIMIT`` setting, or 5 when it's unset or not a positive int."""
    value = getattr(settings, "ACTIONS_TAG_LIMIT", DEFAULT_LIMIT)
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return DEFAULT_LIMIT
