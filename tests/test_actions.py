from importlib.metadata import version
from typing import Any

import pytest
from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.template import Context, Template, TemplateSyntaxError
from django.test import Client
from django.urls import reverse

import verb_actions
from verb_actions.models import Action, Verb, validate_display_template
from verb_actions.signals import action_created

pytestmark = pytest.mark.django_db


@pytest.fixture
def liked() -> Verb:
    return Verb.objects.create(name="liked", public=True)


@pytest.fixture
def alice() -> User:
    return User.objects.create(username="alice")


@pytest.fixture
def admins() -> Group:
    return Group.objects.create(name="admins")


def render(text: str, **context: Any) -> str:
    return Template("{% load verb_actions %}" + text).render(Context(context))


def test_version_matches_metadata() -> None:
    assert verb_actions.__version__ == version("django-verb-actions")


def test_verb_slug_and_str() -> None:
    verb = Verb.objects.create(name="Signed Up")
    assert verb.slug == "signed-up"
    assert str(verb) == "Signed Up"
    kept = Verb.objects.create(name="joined", slug="custom")
    assert kept.slug == "custom"


def test_verb_active() -> None:
    Verb.objects.create(name="a")
    Verb.objects.create(name="b", removed=True)
    assert [v.name for v in Verb.objects.active()] == ["a"]


def test_new_action_creates_and_signals(liked: Verb, alice: User, admins: Group) -> None:
    sent: list[dict[str, Any]] = []

    def receiver(sender: Any, **kwargs: Any) -> None:
        sent.append(kwargs)

    action_created.connect(receiver)
    try:
        action = Action.objects.new_action(alice, admins, "liked", external_id="fb-1")
    finally:
        action_created.disconnect(receiver)

    assert Action.objects.count() == 1
    action.refresh_from_db()
    assert action.source == alice
    assert action.target == admins
    assert action.verb == liked
    assert action.external_id == "fb-1"
    assert sent[0]["action"] == action
    assert sent[0]["verb"] == liked
    assert sent[0]["source"] == alice


def test_new_action_with_verb_object(liked: Verb, alice: User, admins: Group) -> None:
    action = Action.objects.new_action(alice, admins, liked)
    assert action.verb == liked


def test_new_action_unknown_verb(alice: User, admins: Group) -> None:
    with pytest.raises(Verb.DoesNotExist):
        Action.objects.new_action(alice, admins, "nope")
    assert Action.objects.count() == 0


def test_created_is_not_changed_by_save(liked: Verb, alice: User, admins: Group) -> None:
    action = Action.objects.new_action(alice, admins, liked)
    created = action.created
    action.removed = True
    action.save()
    action.refresh_from_db()
    assert action.created == created


def test_display_string(alice: User, admins: Group) -> None:
    verb = Verb.objects.create(name="joined", display_template="{source} has {verb} {target}")
    action = Action.objects.new_action(alice, admins, verb)
    assert action.display_string() == "alice has joined admins"
    assert str(action) == "alice has joined admins"


@pytest.mark.parametrize("value", ["{source} {verb} {target}", "{target} was {verb}", "plain text", "{{x}}"])
def test_display_template_valid(value: str) -> None:
    validate_display_template(value)


@pytest.mark.parametrize(
    "value",
    ["{0}", "{source.password}", "{source.__class__}", "{other}", "{source!r}", "{source:>10}", "{source"],
)
def test_display_template_rejected(value: str) -> None:
    with pytest.raises(ValidationError):
        validate_display_template(value)


def test_public_and_active_filters(alice: User, admins: Group, liked: Verb) -> None:
    private = Verb.objects.create(name="logged in")
    gone = Verb.objects.create(name="old", public=True, removed=True)
    shown = Action.objects.new_action(alice, admins, liked)
    Action.objects.new_action(alice, admins, private)
    Action.objects.new_action(alice, admins, gone)
    Action.objects.create(source=alice, target=admins, verb=liked, removed=True)
    assert list(Action.objects.public()) == [shown]
    assert Action.objects.active().count() == 2


def test_for_object(alice: User, admins: Group, liked: Verb) -> None:
    bob = User.objects.create(username="bob")
    a = Action.objects.new_action(alice, admins, liked)
    b = Action.objects.new_action(admins, alice, liked)
    Action.objects.new_action(bob, admins, liked)
    assert set(Action.objects.for_object(alice)) == {a, b}


def test_newest_first(alice: User, admins: Group, liked: Verb) -> None:
    first = Action.objects.new_action(alice, admins, liked)
    second = Action.objects.new_action(alice, admins, liked)
    assert list(Action.objects.all()) == [second, first]


def test_tag_default_limit(alice: User, admins: Group, liked: Verb) -> None:
    for _ in range(7):
        Action.objects.new_action(alice, admins, liked)
    assert render("{% actions_tag %}").count("<li") == 5


def test_tag_limit_setting(settings: Any, alice: User, admins: Group, liked: Verb) -> None:
    for _ in range(4):
        Action.objects.new_action(alice, admins, liked)
    settings.ACTIONS_TAG_LIMIT = 2
    assert render("{% actions_tag %}").count("<li") == 2


@pytest.mark.parametrize("value", [0, -1, "3", True, None])
def test_tag_bad_limit_setting_uses_default(
    settings: Any, value: Any, alice: User, admins: Group, liked: Verb
) -> None:
    for _ in range(6):
        Action.objects.new_action(alice, admins, liked)
    settings.ACTIONS_TAG_LIMIT = value
    assert render("{% actions_tag %}").count("<li") == 5


def test_tag_with_limit_and_object(alice: User, admins: Group, liked: Verb) -> None:
    bob = User.objects.create(username="bob")
    for _ in range(3):
        Action.objects.new_action(alice, admins, liked)
    Action.objects.new_action(bob, admins, liked)
    assert render("{% actions_tag 2 %}").count("<li") == 2
    assert render("{% actions_tag 10 who %}", who=bob).count("<li") == 1
    assert render('{% actions_tag "3" %}').count("<li") == 3


@pytest.mark.parametrize("text", ['{% actions_tag "x" %}', "{% actions_tag 0 %}", "{% actions_tag -2 %}"])
def test_tag_bad_limit(text: str) -> None:
    with pytest.raises(TemplateSyntaxError):
        render(text)


def test_tag_escapes_html(admins: Group, liked: Verb) -> None:
    evil = User.objects.create(username="<script>x</script>")
    Action.objects.new_action(evil, admins, liked)
    out = render("{% actions_tag %}")
    assert "<script>" not in out
    assert "&lt;script&gt;" in out


def test_tag_empty() -> None:
    assert "No actions yet." in render("{% actions_tag %}")


def test_list_view(client: Client, alice: User, admins: Group, liked: Verb) -> None:
    for _ in range(30):
        Action.objects.new_action(alice, admins, liked)
    resp = client.get(reverse("verb_actions:list"))
    assert resp.status_code == 200
    assert resp.content.decode().count('<li class="action action-liked"') == 25
    assert "?page=2" in resp.content.decode()
    resp = client.get(reverse("verb_actions:list") + "?page=2")
    assert resp.content.decode().count('<li class="action action-liked"') == 5


def test_admin_pages(admin_client: Client, alice: User, admins: Group, liked: Verb) -> None:
    Action.objects.new_action(alice, admins, liked)
    assert admin_client.get(reverse("admin:verb_actions_action_changelist")).status_code == 200
    assert admin_client.get(reverse("admin:verb_actions_verb_changelist")).status_code == 200
    assert admin_client.get(reverse("admin:verb_actions_verb_add")).status_code == 200


def test_migrations_are_current() -> None:
    from io import StringIO

    from django.core.management import call_command

    call_command("makemigrations", "verb_actions", "--check", "--dry-run", stdout=StringIO())


def test_tag_too_many_arguments() -> None:
    with pytest.raises(TemplateSyntaxError):
        render("{% actions_tag 1 2 3 %}")


def test_bad_template_rejected_on_save() -> None:
    with pytest.raises(ValidationError):
        Verb.objects.create(name="x", display_template="{source.password}")


def test_bad_stored_template_falls_back(alice: User, admins: Group) -> None:
    verb = Verb.objects.create(name="joined")
    Verb.objects.filter(pk=verb.pk).update(display_template="{source.password} {")
    action = Action.objects.new_action(alice, admins, "joined")
    assert action.display_string() == "alice joined admins"


def test_deleted_target(alice: User, liked: Verb) -> None:
    group = Group.objects.create(name="tmp")
    action = Action.objects.new_action(alice, group, liked)
    group.delete()
    action.refresh_from_db()
    assert action.display_string() == "alice liked (deleted)"


def test_slug_collisions() -> None:
    assert Verb.objects.create(name="Signed Up").slug == "signed-up"
    assert Verb.objects.create(name="signed-up").slug == "signed-up-2"
    assert Verb.objects.create(name="!!!").slug == "verb"


def test_tag_query_count(django_assert_max_num_queries: Any, alice: User, admins: Group, liked: Verb) -> None:
    for _ in range(10):
        Action.objects.new_action(alice, admins, liked)
    with django_assert_max_num_queries(6):
        render("{% actions_tag 10 %}")


@pytest.mark.parametrize("obj", ["anon", "missing"])
def test_tag_with_unsaved_object_shows_nothing(alice: User, admins: Group, liked: Verb, obj: str) -> None:
    from django.contrib.auth.models import AnonymousUser

    Action.objects.new_action(alice, admins, liked)
    context = {"user": AnonymousUser()} if obj == "anon" else {}
    html = render("{% actions_tag 10 user %}", **context)
    assert "alice" not in html


def test_tag_limit_capped() -> None:
    with pytest.raises(TemplateSyntaxError):
        render("{% actions_tag '99999999999999999999999' %}")
    render("{% actions_tag 100 %}")


def test_stale_content_type_left_out(alice: User, admins: Group, liked: Verb, admin_client: Client) -> None:
    from django.contrib.contenttypes.models import ContentType

    kept = Action.objects.new_action(alice, admins, liked)
    gone = ContentType.objects.create(app_label="removedapp", model="thing")
    Action.objects.create(verb=liked, source_type=gone, source_id="1", target=admins)
    assert list(Action.objects.public()) == [kept]
    assert "alice liked admins" in render("{% actions_tag 10 %}")
    assert admin_client.get(reverse("admin:verb_actions_action_changelist")).status_code == 200


def test_admin_list_query_count(
    django_assert_max_num_queries: Any, admin_client: Client, alice: User, admins: Group, liked: Verb
) -> None:
    for _ in range(10):
        Action.objects.new_action(alice, admins, liked)
    with django_assert_max_num_queries(15):
        admin_client.get(reverse("admin:verb_actions_action_changelist"))
