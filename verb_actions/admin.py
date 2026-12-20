from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from verb_actions.models import Action, ActionQuerySet, Verb


@admin.register(Verb)
class VerbAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["name", "slug", "public", "removed"]
    list_filter = ["public", "removed"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Action)
class ActionAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ["__str__", "verb", "created", "removed"]
    list_filter = ["verb", "removed"]
    list_select_related = ["verb"]
    date_hierarchy = "created"
    readonly_fields = ["created"]

    def get_queryset(self, request: HttpRequest) -> Any:
        queryset: ActionQuerySet = super().get_queryset(request)  # type: ignore[assignment]
        return queryset.loadable().prefetch_related("source", "target")
