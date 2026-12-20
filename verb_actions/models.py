from __future__ import annotations

import string
from typing import Any

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from verb_actions.signals import action_created

DEFAULT_TEMPLATE = "{source} {verb} {target}"
TEMPLATE_FIELDS = {"source", "verb", "target"}


def validate_display_template(value: str) -> None:
    """Allow only the ``{source}``, ``{verb}`` and ``{target}`` fields, with no attribute access."""
    try:
        parsed = list(string.Formatter().parse(value))
    except ValueError as exc:
        raise ValidationError(f"Not a valid template: {exc}") from exc
    for _, field, spec, conversion in parsed:
        if field is None:
            continue
        if field not in TEMPLATE_FIELDS or spec or conversion:
            raise ValidationError(f"Unknown field {{{field}}}. Use only {{source}}, {{verb}} and {{target}}.")


class VerbQuerySet(models.QuerySet["Verb"]):
    def active(self) -> VerbQuerySet:
        return self.filter(removed=False)


class Verb(models.Model):
    """Something a source can do to a target, such as "liked" or "followed"."""

    name = models.CharField(max_length=64, unique=True)
    slug = models.SlugField(max_length=64, unique=True, blank=True)
    #: Whether actions with this verb are shown by the template tag and view.
    public = models.BooleanField(default=False)
    display_template = models.CharField(
        max_length=255,
        default=DEFAULT_TEMPLATE,
        validators=[validate_display_template],
        help_text="Uses {source}, {verb} and {target}.",
    )
    removed = models.BooleanField(default=False)

    objects = VerbQuerySet.as_manager()

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args: Any, **kwargs: Any) -> None:
        validate_display_template(self.display_template)
        if not self.slug:
            self.slug = unique_slug(self.name)
        super().save(*args, **kwargs)


def unique_slug(name: str) -> str:
    """A slug for ``name`` that no other verb has, such as ``signed-up-2``."""
    base = slugify(name)[:56] or "verb"
    slug, n = base, 1
    while Verb.objects.filter(slug=slug).exists():
        n += 1
        slug = f"{base}-{n}"
    return slug


def _stale_type_ids() -> list[int]:
    """Content types left behind by uninstalled apps, whose objects can't be loaded."""
    return [ct.pk for ct in ContentType.objects.all() if ct.model_class() is None]


class ActionQuerySet(models.QuerySet["Action"]):
    def loadable(self) -> ActionQuerySet:
        """Leave out actions whose source or target model no longer exists."""
        stale = _stale_type_ids()
        if not stale:
            return self
        return self.exclude(source_type__in=stale).exclude(target_type__in=stale)

    def active(self) -> ActionQuerySet:
        return self.loadable().filter(removed=False, verb__removed=False)

    def public(self) -> ActionQuerySet:
        return self.active().filter(verb__public=True)

    def for_object(self, obj: models.Model) -> ActionQuerySet:
        """Actions where ``obj`` is the source or the target."""
        ct = ContentType.objects.get_for_model(obj)
        pk = str(obj.pk)
        return self.filter(models.Q(source_type=ct, source_id=pk) | models.Q(target_type=ct, target_id=pk))


class ActionManager(models.Manager["Action"]):
    def get_queryset(self) -> ActionQuerySet:
        return ActionQuerySet(self.model, using=self._db)

    def active(self) -> ActionQuerySet:
        return self.get_queryset().active()

    def public(self) -> ActionQuerySet:
        return self.get_queryset().public()

    def for_object(self, obj: models.Model) -> ActionQuerySet:
        return self.get_queryset().for_object(obj)

    def new_action(
        self, source: models.Model, target: models.Model, verb: Verb | str, **fields: Any
    ) -> Action:
        """Record that ``source`` did ``verb`` to ``target``, and send ``action_created``.

        ``verb`` is a ``Verb`` or a verb name. An unknown name raises ``Verb.DoesNotExist``.
        """
        if isinstance(verb, str):
            verb = Verb.objects.get(name=verb)
        action = self.create(source=source, target=target, verb=verb, **fields)
        action_created.send(sender=Action, action=action, source=source, target=target, verb=verb)
        return action


class Action(models.Model):
    """One action: a source did a verb to a target."""

    verb = models.ForeignKey(Verb, on_delete=models.CASCADE, related_name="actions")
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    source_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="+")
    source_id = models.CharField(max_length=255)
    source = GenericForeignKey("source_type", "source_id")

    target_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="+")
    target_id = models.CharField(max_length=255)
    target = GenericForeignKey("target_type", "target_id")

    #: An id for the action in another system, such as a Facebook action id.
    external_id = models.CharField(max_length=255, blank=True)
    removed = models.BooleanField(default=False)

    objects = ActionManager()

    class Meta:
        ordering = ["-created", "-pk"]
        indexes = [
            models.Index(fields=["source_type", "source_id"]),
            models.Index(fields=["target_type", "target_id"]),
        ]

    def __str__(self) -> str:
        return self.display_string()

    def display_string(self) -> str:
        """The verb's display template filled in with this action's source, verb and target.

        A deleted source or target shows as "(deleted)".
        """
        template = self.verb.display_template
        try:
            validate_display_template(template)
        except ValidationError:
            template = DEFAULT_TEMPLATE
        return template.format(
            source=self.source if self.source is not None else "(deleted)",
            verb=self.verb.name,
            target=self.target if self.target is not None else "(deleted)",
        )
