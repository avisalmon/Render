"""Project-wide error handler dispatch.

Django only allows one handler403/404/500 for the whole project, but the
isolated sub-products (matazim, ustrip, memz, sensorlab, crashtech) each need their own error
pages so none leaks babook's chrome into their walls (REQ-M.2; ustrip spec
§1; memz spec §12.1). This composes them by path prefix rather than teaching
any app about another — they stay unaware of each other's existence,
exactly as their own specs require. Anything outside every prefix falls
through to Django's own defaults, which is what renders babook's own
404.html/500.html.
"""

from django.views import defaults

from books import errors as books_errors
from academia360 import errors as academia360_errors
from industry import errors as industry_errors
from bkm import errors as bkm_errors
from breakout import errors as breakout_errors
from cohort import errors as cohort_errors
from design3d import errors as design3d_errors
from counter import errors as counter_errors
from crashtech import errors as crashtech_errors
from dentist import errors as dentist_errors
from exo import errors as exo_errors
from gallery import errors as gallery_errors
from matazim import errors as matazim_errors
from memz import errors as memz_errors
from sensorlab import errors as sensorlab_errors
from ustrip import errors as ustrip_errors


def page_not_found(request, exception=None):
    if request.path.startswith(matazim_errors.PREFIX):
        return matazim_errors.page_not_found(request, exception)
    if request.path.startswith(ustrip_errors.PREFIX):
        return ustrip_errors.page_not_found(request, exception)
    if request.path.startswith(memz_errors.PREFIX):
        return memz_errors.page_not_found(request, exception)
    if request.path.startswith(sensorlab_errors.PREFIX):
        return sensorlab_errors.page_not_found(request, exception)
    if request.path.startswith(exo_errors.PREFIX):
        return exo_errors.page_not_found(request, exception)
    if request.path.startswith(books_errors.PREFIX):
        return books_errors.page_not_found(request, exception)
    if request.path.startswith(cohort_errors.PREFIX):
        return cohort_errors.page_not_found(request, exception)
    if request.path.startswith(gallery_errors.PREFIX):
        return gallery_errors.page_not_found(request, exception)
    if request.path.startswith(academia360_errors.PREFIX):
        return academia360_errors.page_not_found(request, exception)
    if request.path.startswith(industry_errors.PREFIX):
        return industry_errors.page_not_found(request, exception)
    if request.path.startswith(breakout_errors.PREFIX):
        return breakout_errors.page_not_found(request, exception)
    if request.path.startswith(bkm_errors.PREFIX):
        return bkm_errors.page_not_found(request, exception)
    if request.path.startswith(design3d_errors.PREFIX):
        return design3d_errors.page_not_found(request, exception)
    if request.path.startswith(counter_errors.PREFIX):
        return counter_errors.page_not_found(request, exception)
    if request.path.startswith(crashtech_errors.PREFIX):
        return crashtech_errors.page_not_found(request, exception)
    if request.path.startswith(dentist_errors.PREFIX):
        return dentist_errors.page_not_found(request, exception)
    return defaults.page_not_found(request, exception)


def server_error(request):
    if request.path.startswith(matazim_errors.PREFIX):
        return matazim_errors.server_error(request)
    if request.path.startswith(ustrip_errors.PREFIX):
        return ustrip_errors.server_error(request)
    if request.path.startswith(memz_errors.PREFIX):
        return memz_errors.server_error(request)
    if request.path.startswith(sensorlab_errors.PREFIX):
        return sensorlab_errors.server_error(request)
    if request.path.startswith(exo_errors.PREFIX):
        return exo_errors.server_error(request)
    if request.path.startswith(books_errors.PREFIX):
        return books_errors.server_error(request)
    if request.path.startswith(cohort_errors.PREFIX):
        return cohort_errors.server_error(request)
    if request.path.startswith(gallery_errors.PREFIX):
        return gallery_errors.server_error(request)
    if request.path.startswith(academia360_errors.PREFIX):
        return academia360_errors.server_error(request)
    if request.path.startswith(industry_errors.PREFIX):
        return industry_errors.server_error(request)
    if request.path.startswith(breakout_errors.PREFIX):
        return breakout_errors.server_error(request)
    if request.path.startswith(bkm_errors.PREFIX):
        return bkm_errors.server_error(request)
    if request.path.startswith(design3d_errors.PREFIX):
        return design3d_errors.server_error(request)
    if request.path.startswith(counter_errors.PREFIX):
        return counter_errors.server_error(request)
    if request.path.startswith(crashtech_errors.PREFIX):
        return crashtech_errors.server_error(request)
    if request.path.startswith(dentist_errors.PREFIX):
        return dentist_errors.server_error(request)
    return defaults.server_error(request)


def permission_denied(request, exception=None):
    # ustrip has no handler403 of its own — its family-group gate renders
    # its own access-denied page directly rather than raising (access.py).
    if request.path.startswith(matazim_errors.PREFIX):
        return matazim_errors.permission_denied(request, exception)
    if request.path.startswith(memz_errors.PREFIX):
        return memz_errors.permission_denied(request, exception)
    if request.path.startswith(sensorlab_errors.PREFIX):
        return sensorlab_errors.permission_denied(request, exception)
    if request.path.startswith(exo_errors.PREFIX):
        return exo_errors.permission_denied(request, exception)
    if request.path.startswith(books_errors.PREFIX):
        return books_errors.permission_denied(request, exception)
    if request.path.startswith(cohort_errors.PREFIX):
        return cohort_errors.permission_denied(request, exception)
    if request.path.startswith(gallery_errors.PREFIX):
        return gallery_errors.permission_denied(request, exception)
    if request.path.startswith(academia360_errors.PREFIX):
        return academia360_errors.permission_denied(request, exception)
    if request.path.startswith(industry_errors.PREFIX):
        return industry_errors.permission_denied(request, exception)
    if request.path.startswith(breakout_errors.PREFIX):
        return breakout_errors.permission_denied(request, exception)
    if request.path.startswith(bkm_errors.PREFIX):
        return bkm_errors.permission_denied(request, exception)
    if request.path.startswith(design3d_errors.PREFIX):
        return design3d_errors.permission_denied(request, exception)
    if request.path.startswith(counter_errors.PREFIX):
        return counter_errors.permission_denied(request, exception)
    if request.path.startswith(crashtech_errors.PREFIX):
        return crashtech_errors.permission_denied(request, exception)
    if request.path.startswith(dentist_errors.PREFIX):
        return dentist_errors.permission_denied(request, exception)
    return defaults.permission_denied(request, exception)
