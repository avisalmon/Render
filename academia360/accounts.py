"""Signing up with an email and password, and a forgotten password (Avi,
2026-12-13: people without a Google account, such as a work address, could
only come in through an invitation; there was no sign-up and no way back
from a lost password).

Both ways prove the address the same way an invitation does: a link is
mailed to it, and only that link opens the next step.

- Sign-up gives an account with no role. Reading is what the public reads;
  a role is asked for on /join/ and given by an admin, as before. Signing up
  never grants anything.
- The answer on screen is the same whether or not the address has an
  account, so the form cannot be used to find out who is a member.
- One mail per address per few minutes, a cap per visitor, and a cap for the
  whole site, so the form cannot be used to flood anyone's mailbox.
"""

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_http_methods

from . import mail, people

SIGNUP_SALT = "academia360.signup"
SIGNUP_DAYS = 2
MAIL_GAP_SECONDS = 300      # one mail per address per 5 minutes
VISITOR_MAILS_PER_HOUR = 10  # and at most this many from one visitor an hour
# Security sweep 2026-12-25: the visitor is read from X-Forwarded-For, whose
# first entry the visitor writes, so a made-up address per post walked around
# the per-visitor cap and mailed any number of strangers. Every mail also
# counts toward one cap for the whole site, which no header changes.
SITE_MAILS_PER_HOUR = 40
SITE_KEY = "a360-acct-mail-all"  # not under the per-visitor prefix, so no header can name it
BACKEND = "django.contrib.auth.backends.ModelBackend"


def _clean_email(raw):
    email = (raw or "").strip().lower()[:254]
    try:
        validate_email(email)
    except ValidationError:
        return ""
    return email


def _visitor(request):
    return (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
            or request.META.get("REMOTE_ADDR", "") or "unknown")


def _may_mail(request, email):
    """False when this address had a mail a moment ago, or this visitor sent
    too many. Counts the attempt when it is allowed."""
    by_address = f"a360-acct-mail:{email}"
    by_visitor = f"a360-acct-visitor:{_visitor(request)}"
    if cache.get(by_address):
        return False
    if (cache.get(by_visitor) or 0) >= VISITOR_MAILS_PER_HOUR:
        return False
    if (cache.get(SITE_KEY) or 0) >= SITE_MAILS_PER_HOUR:
        return False
    cache.set(by_address, 1, MAIL_GAP_SECONDS)
    for counter in (by_visitor, SITE_KEY):
        try:
            cache.incr(counter)
        except ValueError:
            cache.set(counter, 1, 3600)
    return True


def _usable_account(email):
    user = people.find_account(email)
    return user if user is not None and user.is_active else None


def reset_link(user, base):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return base + reverse("academia360:password_reset", args=[uid, token])


def signup_link(email, base):
    token = signing.dumps({"email": email}, salt=SIGNUP_SALT)
    return base + reverse("academia360:signup_finish", args=[token])


def _mail_reset(user, base):
    return mail.send(
        "קביעת סיסמה",
        "שלום,\n\nהתקבלה בקשה לקבוע סיסמה לחשבון באתר אקדמיה 360° של הכתובת הזאת.\n"
        f"לקביעת סיסמה (הקישור תקף שלושה ימים ולשימוש אחד):\n{reset_link(user, base)}\n\n"
        "אם לא ביקשת זאת, אין צורך לעשות דבר. הסיסמה הקיימת נשארת כפי שהיא.",
        user.email)


# --- sign-up -----------------------------------------------------------------

@require_http_methods(["GET", "POST"])
def signup(request):
    """Ask for an email; mail it a link to choose a password."""
    if request.user.is_authenticated:
        return redirect("academia360:join")
    context = {"section": "", "email": "", "error": "", "sent": False}
    if request.method == "POST":
        email = _clean_email(request.POST.get("email"))
        context["email"] = email or request.POST.get("email", "")[:254]
        if not email:
            context["error"] = "כתובת הדואר האלקטרוני אינה תקינה."
            return render(request, "academia360/signup.html", context, status=400)
        if _may_mail(request, email):
            base = mail.base_url(request)
            existing = _usable_account(email)
            if existing is not None:
                # Already a member: the link sets a new password instead.
                _mail_reset(existing, base)
            else:
                mail.send(
                    "השלמת ההרשמה",
                    "שלום,\n\nהתקבלה בקשה לפתוח חשבון באתר אקדמיה 360° לכתובת הזאת.\n"
                    f"להשלמת ההרשמה ולבחירת סיסמה (הקישור תקף יומיים):\n{signup_link(email, base)}\n\n"
                    "לאחר ההרשמה ניתן להגיש בקשת הרשאה כחבר/ת ועדת המעקב או כמוביל/ת התכנית במוסד.\n"
                    "אם לא ביקשת זאת, אין צורך לעשות דבר.",
                    email)
        context["sent"] = True
    return render(request, "academia360/signup.html", context)


@require_http_methods(["GET", "POST"])
def signup_finish(request, token):
    """The mailed link: choose a password, the account is made, signed in."""
    try:
        email = signing.loads(token, salt=SIGNUP_SALT, max_age=SIGNUP_DAYS * 86400)["email"]
    except (signing.BadSignature, KeyError, TypeError):
        return render(request, "academia360/signup_finish.html",
                      {"section": "", "refusal": "הקישור אינו תקף או שפג תוקפו. ניתן לבקש קישור חדש."}, status=410)
    context = {"section": "", "email": email, "errors": []}
    if _usable_account(email) is not None:
        context["refusal"] = "לכתובת הזאת כבר יש חשבון באתר. ניתן להיכנס, או לקבוע סיסמה חדשה."
        return render(request, "academia360/signup_finish.html", context, status=409)
    if request.method == "POST":
        context["errors"] = _password_errors(request)
        if not context["errors"]:
            user = people.make_account(email, request.POST["password"])
            if user is None:
                context["refusal"] = "לכתובת הזאת כבר יש חשבון באתר. ניתן להיכנס, או לקבוע סיסמה חדשה."
                return render(request, "academia360/signup_finish.html", context, status=409)
            login(request, user, backend=BACKEND)
            messages.success(request, "החשבון נפתח. כדי לראות את התכנים של הוועדה או של מובילי התכנית, "
                                      "יש להגיש כאן בקשת הרשאה. מנהל האתר יאשר אותה.")
            return redirect("academia360:join")
        return render(request, "academia360/signup_finish.html", context, status=400)
    return render(request, "academia360/signup_finish.html", context)


# --- forgotten password --------------------------------------------------------

@require_http_methods(["GET", "POST"])
def password_forgot(request):
    context = {"section": "", "email": "", "error": "", "sent": False}
    if request.method == "POST":
        email = _clean_email(request.POST.get("email"))
        context["email"] = email or request.POST.get("email", "")[:254]
        if not email:
            context["error"] = "כתובת הדואר האלקטרוני אינה תקינה."
            return render(request, "academia360/password_forgot.html", context, status=400)
        user = _usable_account(email)
        if user is not None and user.email and _may_mail(request, email):
            _mail_reset(user, mail.base_url(request))
        context["sent"] = True
    return render(request, "academia360/password_forgot.html", context)


@require_http_methods(["GET", "POST"])
def password_reset(request, uidb64, token):
    User = get_user_model()
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)), is_active=True)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        user = None
    if user is None or not default_token_generator.check_token(user, token):
        return render(request, "academia360/password_reset.html",
                      {"section": "", "refusal": "הקישור אינו תקף, כבר נוצל או שפג תוקפו. ניתן לבקש קישור חדש."},
                      status=410)
    context = {"section": "", "email": user.email, "errors": []}
    if request.method == "POST":
        context["errors"] = _password_errors(request, user)
        if not context["errors"]:
            user.set_password(request.POST["password"])
            user.save(update_fields=["password"])
            login(request, user, backend=BACKEND)
            messages.success(request, "הסיסמה נקבעה, ונכנסת לאתר.")
            return redirect("academia360:me")
        return render(request, "academia360/password_reset.html", context, status=400)
    return render(request, "academia360/password_reset.html", context)


def _password_errors(request, user=None):
    pw1, pw2 = request.POST.get("password", ""), request.POST.get("password2", "")
    if pw1 != pw2:
        return ["שתי הסיסמאות שונות."]
    try:
        validate_password(pw1, user)
    except ValidationError as exc:
        return list(exc.messages)
    return []
