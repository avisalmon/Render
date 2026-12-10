"""One way to record a write (data model section 9)."""
from django.forms.models import model_to_dict

from .models import ChangeLog


def actor_kind(request):
    return ChangeLog.AGENT if getattr(request, "industry_agent", False) else ChangeLog.PERSON


def snapshot(obj):
    return {k: ("" if v is None else str(v)) for k, v in model_to_dict(obj).items()}


def record(obj, action, by=None, kind=ChangeLog.PERSON, before=None, reason="", batch=""):
    name, row = type(obj).__name__, str(obj.pk)
    user = by if getattr(by, "is_authenticated", False) else None
    if action == "update" and before is not None:
        after = snapshot(obj)
        rows = [ChangeLog(model=name, row=row, action=action, field=k, old=before.get(k, ""), new=v,
                          by=user, actor_kind=kind, reason=reason, batch=batch)
                for k, v in after.items() if before.get(k, "") != v]
        ChangeLog.objects.bulk_create(rows)
        return
    ChangeLog.objects.create(model=name, row=row, action=action, by=user, actor_kind=kind,
                             new=str(snapshot(obj)) if action == "create" else "",
                             old=str(before or "") if action == "delete" else "",
                             reason=reason, batch=batch)
