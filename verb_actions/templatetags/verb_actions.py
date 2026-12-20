from __future__ import annotations

from typing import Any

from django import template
from django.db import models

from verb_actions.conf import tag_limit
from verb_actions.models import Action

register = template.Library()

MAX_LIMIT = 100


@register.inclusion_tag("verb_actions/actions_tag.html")
def actions_tag(limit: Any = None, obj: Any = None) -> dict[str, Any]:
    """Show the latest public actions.

    ``{% actions_tag %}`` shows ``ACTIONS_TAG_LIMIT`` actions (5 by default),
    ``{% actions_tag 10 %}`` shows 10, and ``{% actions_tag 10 user %}`` shows
    the actions where ``user`` is the source or the target. An object that
    isn't saved, such as an anonymous user, shows none.
    """
    if limit is None:
        count = tag_limit()
    else:
        try:
            count = int(limit)
        except (TypeError, ValueError):
            raise template.TemplateSyntaxError(f"actions_tag needs a whole number, got {limit!r}") from None
        if not 1 <= count <= MAX_LIMIT:
            raise template.TemplateSyntaxError(
                f"actions_tag needs a number from 1 to {MAX_LIMIT}, got {count}"
            )
    actions = Action.objects.public()
    if obj is not None:
        # An anonymous user or a missing variable has no actions.
        if isinstance(obj, models.Model) and obj.pk is not None:
            actions = actions.for_object(obj)
        else:
            actions = actions.none()
    return {"actions": actions.select_related("verb").prefetch_related("source", "target")[:count]}
