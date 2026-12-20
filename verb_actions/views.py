from typing import Any

from django.views.generic import ListView

from verb_actions.models import Action


class ActionListView(ListView):  # type: ignore[type-arg]
    """A page of the latest public actions."""

    template_name = "verb_actions/action_list.html"
    context_object_name = "actions"
    paginate_by = 25

    def get_queryset(self) -> Any:
        return Action.objects.public().select_related("verb").prefetch_related("source", "target")
