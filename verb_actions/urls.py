from django.urls import path

from verb_actions.views import ActionListView

app_name = "verb_actions"

urlpatterns = [
    path("", ActionListView.as_view(), name="list"),
]
