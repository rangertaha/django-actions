# django-actions

[![Release](https://github.com/rangertaha/django-actions/actions/workflows/release.yml/badge.svg)](https://github.com/rangertaha/django-actions/actions/workflows/release.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://rangertaha.github.io/django-actions/coverage.json)](https://rangertaha.github.io/django-actions/)
[![PyPI](https://img.shields.io/pypi/v/django-verb-actions)](https://pypi.org/project/django-verb-actions/)
[![Python](https://img.shields.io/pypi/pyversions/django-verb-actions)](https://pypi.org/project/django-verb-actions/)
[![Django](https://img.shields.io/pypi/djversions/django-verb-actions)](https://pypi.org/project/django-verb-actions/)
[![Docs](https://img.shields.io/badge/docs-github.io-blue.svg)](https://rangertaha.github.io/django-actions/)
[![License](https://img.shields.io/github/license/rangertaha/django-actions)](https://github.com/rangertaha/django-actions/blob/master/LICENSE)

A simple Django app that records actions, such as "alice liked admins", and a template tag that shows the latest ones.

An action is a source object, a verb and a target object. The source and target can be any model.

* Verbs with their own display template, like `{source} has {verb} {target}`
* Public and private verbs, so backend actions stay out of the feed
* An `action_created` signal
* A template tag, a paginated list view and admin pages

Docs: https://rangertaha.github.io/django-actions/

## Requirements

* Python 3.11 or newer
* Django 5.2 or newer

## Installation

```bash
pip install django-verb-actions
```

Add `verb_actions` to `INSTALLED_APPS`, after `django.contrib.contenttypes`:

```python
INSTALLED_APPS = [
    ...
    "django.contrib.contenttypes",
    "verb_actions",
]
```

Include the URLs if you want the list page, and create the tables:

```python
path("actions/", include("verb_actions.urls")),
```

```bash
python manage.py migrate
```

## Usage

Create a verb in the admin or in code, then record actions with it:

```python
from verb_actions.models import Action, Verb

Verb.objects.create(name="liked", public=True)

Action.objects.new_action(source=request.user, target=post, verb="liked")
```

Show the latest public actions in a template:

```django
{% load verb_actions %}

{% actions_tag %}          {# ACTIONS_TAG_LIMIT actions, 5 by default #}
{% actions_tag 10 %}       {# the latest 10 #}
{% actions_tag 10 user %}  {# the latest 10 where user is the source or target #}
```

React to new actions with the signal:

```python
from django.dispatch import receiver
from verb_actions.signals import action_created

@receiver(action_created)
def notify(sender, action, source, target, verb, **kwargs):
    ...
```

## Settings

`ACTIONS_TAG_LIMIT`: how many actions `{% actions_tag %}` shows with no number given. Defaults to 5.

## Upgrading from 0.0.1

0.0.1 was never released on PyPI, and it doesn't run on any supported Django. The app is now `verb_actions` (it was `actions`), the models are `Verb` and `Action` (they were `VerbModel` and `ActionModel`), and the tag library is `verb_actions` (it was `actions_tag`). Start with a fresh `migrate`.

## License

MIT, see [LICENSE](https://github.com/rangertaha/django-actions/blob/master/LICENSE).
