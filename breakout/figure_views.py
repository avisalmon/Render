"""The drawn figures in the editor (B.6.3, spec 4b).

A figure is a `Figure` row on a station: the key of a drawing in the
library and its content in `params`. The form is built from the figure's
own `fields`, and its answers reach the row only through `figures.clean`.
The page links to the figure alone as a PDF, so the teacher sees the
drawing before it goes into the prints.
"""

from django import forms
from django.contrib import messages
from django.db.models import Max
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie

from . import access
from .edit_views import _ctx, _mine, touch
from .models import Figure, Station
from .sheets import figures


def _form_value(kind, name, params):
    """A param as the textarea shows it: one item per line; a grid's rows
    with "|" where the heavier line goes; marks as row,col lines."""
    value = params.get(name)
    if value is None:
        return None
    if kind == "cells":
        split = params.get("split_col") or 0
        lines = []
        for row in value:
            cells = [c or "-" for c in row]
            if split:
                cells = cells[:split] + ["|"] + cells[split:]
            lines.append(" ".join(cells))
        return "\n".join(lines)
    if kind == "pairs":
        return "\n".join(f"{r},{c}" for r, c in value)
    if kind == "lines":
        return "\n".join(value)
    return value


def form_for(cls, data=None, params=None):
    """A Django form with one field per figure field, filled from params."""
    params = params or {}
    fields, initial = {}, {}
    for name, label, kind, help_text in cls.fields:
        if kind == "int":
            fields[name] = forms.IntegerField(label=label, help_text=help_text, required=False)
        elif kind == "bool":
            fields[name] = forms.BooleanField(label=label, help_text=help_text, required=False)
        elif kind in ("lines", "cells", "pairs"):
            fields[name] = forms.CharField(label=label, help_text=help_text, required=False,
                                           widget=forms.Textarea(attrs={"rows": 5 if kind == "cells" else 3, "dir": "auto"}))
        else:
            fields[name] = forms.CharField(label=label, help_text=help_text, required=False,
                                           widget=forms.TextInput(attrs={"dir": "auto"}))
        value = _form_value(kind, name, params)
        if value is not None:
            initial[name] = value
    form_class = type("FigureForm", (forms.Form,), fields)
    return form_class(data, initial=initial)


def _save(cls, row, form):
    """Clean the posted content through the figure; True when saved."""
    if not form.is_valid():
        return False
    params, errors = cls.clean(form.cleaned_data)
    if errors:
        for e in errors:
            form.add_error(None, e)
        return False
    row.params = params
    row.save()
    touch(row.station.experience)
    return True


@access.signed_in
@ensure_csrf_cookie
def station_figure(request, slug, pk, figure_pk=None):
    exp = _mine(request, slug)
    station = get_object_or_404(Station, pk=pk, experience=exp)
    if figure_pk:
        row = get_object_or_404(Figure, pk=figure_pk, station=station)
        if request.method == "POST" and request.POST.get("action") == "delete":
            row.delete()
            touch(exp)
            messages.success(request, "התרשים הוסר.")
            return redirect("breakout:edit_station", exp.slug, station.pk)
    else:
        key = request.GET.get("key") or request.POST.get("key")
        if key not in figures.FIGURES:
            raise Http404
        order = (station.figures.aggregate(m=Max("order"))["m"] or 0) + 1
        row = Figure(station=station, key=key, order=order)
    cls = figures.FIGURES[row.key]
    form = form_for(cls, request.POST or None, row.params)
    if request.method == "POST" and _save(cls, row, form):
        messages.success(request, f"{cls.label} נשמר לתחנה {station.order}.")
        return redirect("breakout:edit_station", exp.slug, station.pk)
    return render(request, "breakout/edit/figure.html", _ctx(exp, "stations", form=form, figure=cls, row=row, station=station))


@access.signed_in
def figure_pdf(request, slug, pk, figure_pk):
    """The figure alone on a page, as it will print."""
    exp = _mine(request, slug)
    row = get_object_or_404(Figure, pk=figure_pk, station__pk=pk, station__experience=exp)
    fig = figures.for_row(row)
    import io

    return FileResponse(io.BytesIO(figures.render_pdf(fig, f"תחנה {row.station.order}: {fig.label}")),
                        content_type="application/pdf", filename=f"figure-{row.pk}.pdf")
