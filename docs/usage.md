# Usage

## Installation

```bash
pip install django-verb-actions
```

Add `verb_actions` to `INSTALLED_APPS` after `django.contrib.contenttypes`, then run `python manage.py migrate`. Include `verb_actions.urls` if you want the list page:

```python
path("actions/", include("verb_actions.urls")),
```

## Verbs

A {class}`~verb_actions.models.Verb` is something a source can do to a target. Only actions with a `public` verb show up in the template tag and the list page, so verbs for backend events can stay private.

Each verb has a display template. It can use `{source}`, `{verb}` and `{target}`, and nothing else:

```python
Verb.objects.create(name="joined", public=True, display_template="{source} has {verb} {target}")
```

Removing a verb (`removed=True`) hides all of its actions.

## Recording actions

```python
from verb_actions.models import Action

action = Action.objects.new_action(source=request.user, target=group, verb="joined")
action.display_string()  # "alice has joined admins"
```

`verb` is a `Verb` or a verb name. An unknown name raises `Verb.DoesNotExist`. Extra keyword arguments are saved on the action, such as `external_id` for an id in another system.

## Querying

```python
Action.objects.public()           # not removed, verb public and not removed
Action.objects.active()           # not removed, verb not removed
Action.objects.for_object(user)   # user is the source or the target
```

Actions come newest first.

## Template tag

```django
{% load verb_actions %}

{% actions_tag %}
{% actions_tag 10 %}
{% actions_tag 10 user %}
```

With no number, the tag shows `ACTIONS_TAG_LIMIT` actions, or 5 when the setting isn't a positive whole number. A number must be from 1 to 100. The list is rendered from `verb_actions/actions_tag.html`, which you can override.

## Signal

`verb_actions.signals.action_created` is sent by `new_action` with `action`, `source`, `target` and `verb`.

## List page

`verb_actions:list` shows the public actions, 25 per page, from `verb_actions/action_list.html`.
