import django.dispatch

#: Sent after an action is recorded, with ``action``, ``source``, ``target`` and ``verb``.
action_created = django.dispatch.Signal()
