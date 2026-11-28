"""The drawn machines in the editor (B.6.2, spec 4a).

A machine is a `Printable` with a machine's `generator` key and its content
in `params`. A station may have any number; the final lock has at most one
(`m_lock`, no station). The form is built from the machine's own `fields`,
and its answers reach the row only through `machines.clean`.
"""

from django import forms
from django.contrib import messages
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie

from . import access
from .edit_views import _ctx, _mine, touch
from .models import Printable, Station
from .sheets import machines


def form_for(cls, data=None, params=None):
    """A Django form with one field per machine field, filled from params."""
    params = params or {}
    fields, initial = {}, {}
    for name, label, kind, help_text in cls.fields:
        if kind == "int":
            fields[name] = forms.IntegerField(label=label, help_text=help_text, required=False)
        elif kind == "bool":
            fields[name] = forms.BooleanField(label=label, help_text=help_text, required=False)
        elif kind == "cards":
            fields[name] = forms.CharField(label=label, help_text=help_text, required=False,
                                           widget=forms.Textarea(attrs={"rows": 8, "dir": "auto"}))
        else:
            fields[name] = forms.CharField(label=label, help_text=help_text, required=False,
                                           widget=forms.TextInput(attrs={"dir": "auto"}))
        value = params.get(name)
        if kind == "cards":
            value = "\n".join(f"{c.get('mark', '')} | {c.get('text', '')}" for c in value or [])
        if value is not None:
            initial[name] = value
    form_class = type("MachineForm", (forms.Form,), fields)
    return form_class(data, initial=initial)


def _save(request, cls, row, form):
    """Clean the posted content through the machine; True when saved."""
    if not form.is_valid():
        return False
    params, errors = cls.clean(form.cleaned_data)
    if errors:
        for e in errors:
            form.add_error(None, e)
        return False
    row.params = params
    row.save()
    touch(row.experience)
    return True


@access.signed_in
@ensure_csrf_cookie
def station_machine(request, slug, pk, printable_pk=None):
    exp = _mine(request, slug)
    station = get_object_or_404(Station, pk=pk, experience=exp)
    if printable_pk:
        row = get_object_or_404(Printable, pk=printable_pk, station=station, generator__in=machines.STATION_MACHINES)
    else:
        key = request.GET.get("key") or request.POST.get("key")
        if key not in machines.STATION_MACHINES:
            raise Http404
        order = (station.printables.aggregate(m=Max("order"))["m"] or 0) + 1
        row = Printable(experience=exp, station=station, generator=key, kind="cut_out",
                        title=machines.MACHINES[key].title, order=order)
    cls = machines.MACHINES[row.generator]
    form = form_for(cls, request.POST or None, row.params)
    if request.method == "POST" and _save(request, cls, row, form):
        messages.success(request, f"{cls.label} נשמר לתחנה {station.order}.")
        return redirect("breakout:edit_station", exp.slug, station.pk)
    return render(request, "breakout/edit/machine.html", _ctx(
        exp, "stations", form=form, machine=cls, row=row, station=station,
        matches=machines.matches(row.generator, row.params, station.solution, station.contribution) if row.pk else None,
    ))


@access.signed_in
@ensure_csrf_cookie
def lock_machine(request, slug):
    exp = _mine(request, slug)
    lock = getattr(exp, "final_lock", None)
    row = exp.printables.filter(station__isnull=True, generator="m_lock").first()
    if request.method == "POST" and request.POST.get("action") == "delete":
        if row:
            row.delete()
            touch(exp)
            messages.success(request, "המנעול המצויר הוסר.")
        return redirect("breakout:edit_lock", exp.slug)
    if row is None:
        order = (exp.printables.aggregate(m=Max("order"))["m"] or 0) + 1
        row = Printable(experience=exp, generator="m_lock", kind="cut_out", title=machines.PaperLock.title, order=order,
                        params={"code": lock.final_code if lock else ""})
    cls = machines.PaperLock
    form = form_for(cls, request.POST or None, row.params)
    if request.method == "POST" and _save(request, cls, row, form):
        messages.success(request, "המנעול המצויר נשמר.")
        return redirect("breakout:edit_lock", exp.slug)
    return render(request, "breakout/edit/machine.html", _ctx(
        exp, "lock", form=form, machine=cls, row=row, station=None,
        matches=machines.matches("m_lock", row.params, lock.final_code if lock else "") if row.pk else None,
    ))
