# Changelog

## [Unreleased]

## [0.1.0]

### Changed

- Rewritten for Python 3.11+ and Django 5.2+. The app is `verb_actions`, the models are `Verb` and `Action`, and the template tag library is `verb_actions`.
- Published on PyPI as `django-verb-actions`, since `django-actions` is taken.
- The license in the package metadata is MIT, matching LICENSE. It said BSD before.
- Source and target ids are stored as text, so models with UUID or string keys work.

### Removed

- `VerbModel.meta_data_type` and `VerbModel.objects.resolve_verb_string`. `new_action` takes a verb name directly.

### Added

- `action_created` signal, sent with the new action.
- `Action.objects.public()`, `active()` and `for_object(obj)`.
- `{% actions_tag limit obj %}` to show the actions of one object.
- A paginated list view, migrations, admin filters, type hints and tests.

### Fixed

- The template tag filtered on an `active` field that doesn't exist, so it always failed.
- `new_action` sent a signal but never saved the action.
- `{% actions_tag %}` failed when `ACTIONS_TAG_LIMIT` wasn't set.
- The tag didn't escape object names, so a name with HTML was rendered as HTML.
- Saving an action changed its date. It's now set once, when the action is created.
- Verbs' display templates were never used. They're used now, and take only `{source}`, `{verb}` and `{target}`.
- Too many tag arguments raised `TypeError` instead of a template error.
- `{% actions_tag 10 user %}` with an anonymous user or a missing variable shows nothing instead of failing.
- Actions pointing at models from uninstalled apps are left out instead of breaking the feed.
- Verbs whose names slugify the same, like "Signed Up" and "signed-up", get different slugs instead of failing.

## [0.0.1] - 2014-04-19

- Initial version.

[Unreleased]: https://github.com/rangertaha/django-actions/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/rangertaha/django-actions/releases/tag/v0.1.0
[0.0.1]: https://github.com/rangertaha/django-actions/tree/69efe86a156e723197f3a9d5d474e7bb9689a393
