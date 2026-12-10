"""Which apps a person has, and the one place that decides it.

`main_spec.md` §0.5, REQ-13.1. Avi answered ACT-27 on 2026-09-21 by listing the
apps and their audiences: memz everyone, מט״צים everyone, SensorLab everyone,
ustrip the family, the house him alone. exo was added on 2026-09-30, everyone,
on the same reasoning as מט״צים: its front half is public and its builder is
invite-only, which is the app's door to police rather than the portal's.

**Why one function instead of a list on the home page.** The portal and each
app's own door are two places asking the same question, and two answers drift.
The drift is invisible in exactly the way that costs something: a card that
refuses when clicked, or a hidden card whose URL still opens. This repo has
made that mistake twice and fixed it twice the same way, by making one function
the only place the question is answered (REQ-M.144 for tenancy,
`visible_course_slugs` for courses). So `visible_apps` and `may_enter` are the
same decision seen from two sides, and a sweep in `test_spr_13_1.py` asks both
about every app for every kind of person and fails if they ever differ.

**Three kinds of audience, because that is what the answer contained**, and all
three already existed in the code before this module did:

- `EVERYONE` — every signed-in person. It says nothing about what they see
  *inside*: מט״צים is open to everyone and still shows a stranger its front
  door rather than a member's screens.
- `GROUP` — membership of a Django group. ustrip has used `family` since it
  was built.
- `PEOPLE` — a named list, read from settings rather than written here, so
  changing who may see the house is a deploy setting and not a code change.

**Nothing here imports an app.** babook may not depend on the things that
depend on it, so the rules are expressed in babook's own terms: a group name, a
settings key. An app's door is welcome to ask this module; this module asks no
app anything.

**Staff get no bypass, on purpose.** A superuser can already reach any row
through /admin/, so a bypass here buys nothing, and the two rules that are not
"everyone" are the two that are actually about privacy: a family's trip and one
household's cameras. Fail shut and let the list decide.
"""

from dataclasses import dataclass

from django.conf import settings

EVERYONE = "everyone"
GROUP = "group"
PEOPLE = "people"


@dataclass(frozen=True)
class App:
    """One app, as the portal needs to know it.

    `name` and `blurb` are what a person reads on the card. Deliberately short:
    this is a directory, and anything longer belongs in the app's own docs.
    """

    slug: str
    name: str
    path: str
    audience: str
    blurb: str
    key: str = ""  # the group name, or the settings key holding the list
    admin_bypass: bool = False  # see below; only ustrip declares it
    icon: str = "box"           # a Bootstrap icon name, for the nav
    # Where babook shows the app, as distinct from who may open it. The door
    # (`may_enter`) never reads these two. Avi, 2026-10-03: ustrip is reached
    # by its own address and not from babook, and the house is linked for
    # him alone even though its own allow-list still opens it for others.
    listed: bool = True
    card_admin_only: bool = False


APPS = [
    App(
        slug="matazim",
        icon="mortarboard",
        name="מט״צים",
        path="/matazim/",
        audience=EVERYONE,
        blurb="תוכנית מנהיגות טכנולוגית צעירה: לומדים, יוצרים, מדריכים ומוסמכים.",
    ),
    App(
        slug="sensorlab",
        icon="phone-vibrate",
        name="SensorLab",
        path="/sensorlab/",
        audience=EVERYONE,
        blurb="מעבדת פיזיקה בטלפון: החיישנים של המכשיר הם ציוד המעבדה.",
    ),
    App(
        slug="blackjack",
        icon="suit-spade",
        name="blackjack",
        path="/blackjack/",
        audience=EVERYONE,
        blurb="ללמוד לשחק בלקג'ק נכון: טבלאות החלטה, תרגול יד אחרי יד, ומאמן שזוכר אתכם.",
    ),
    App(
        slug="memz",
        icon="emoji-laughing",
        name="memz",
        path="/memz/",
        audience=EVERYONE,
        blurb="יוצרים ממים, ומשחקים משחק כתוביות והצבעה עם חברים.",
    ),
    App(
        slug="exo",
        icon="stars",
        name="exo",
        path="/exo/",
        audience=EVERYONE,
        # EVERYONE for the same reason מט״צים is: the handout, the
        # thirteen attributes and the museum are open to anybody, and the
        # builder behind them is invite-only. That is the app's own door to
        # police, not the portal's. A card that only appeared for approved
        # members would hide the public half from everybody who might want
        # to ask for the other one.
        blurb="ארגונים אקספוננציאליים: מהרעיון שלך לכתבה בעיתון מהעתיד.",
    ),
    App(
        slug="books",
        icon="book",
        name="ספרים",
        path="/books/",
        audience=EVERYONE,
        # Avi, 2026-10-20: "add it as a link to the babook main cards", to let
        # people play with it. Books has its own sign in and onboarding; its
        # tiers are its own door to police (books/tiers.py), not the portal's.
        blurb="צלמו מדף, והספרים שלכם בקטלוג. השאלה, החלפה וקריאה עם שכנים.",
    ),
    App(
        slug="design3d",
        icon="box",
        name="design3d",
        path="/design3d/",
        audience=EVERYONE,
        # Avi, 2026-10-29: a card on the main page. EVERYONE for the reason
        # exo is: the app is invite-only and its own door polices that (a
        # request form, Avi approves), so a card only for approved people
        # would hide the way to ask from everybody else.
        blurb="מתארים חלק, מצלמים סקיצה או חפץ, ומקבלים קובץ מוכן להדפסה בתלת־ממד.",
    ),
    App(
        slug="bkm",
        icon="journal-code",
        name="BKM",
        path="/bkm/",
        audience=EVERYONE,
        # Avi, 2026-10-29: a card on the main page. The wall is public; the
        # app's own door asks for sign-in before anything opens.
        blurb="מדריכי BKM של אבי: איך בונים פרויקט מההתחלה ועד הסוף, ותערוכה של מה שבניתם.",
    ),
    App(
        slug="gallery",
        icon="easel",
        name="גלריה 10x",
        path="/gallery/",
        audience=EVERYONE,
        # Avi, 2026-11-09: "add a card for this app on babook". The gallery is
        # open to everyone, signed in or not; the card is for signed-in people
        # like every EVERYONE app.
        blurb="מה שבוגרי הדרכות 10x engineer בנו: דפים, סקילים ל-Claude Code ול-Copilot, ו-BKM.",
    ),
    App(
        slug="ustrip",
        icon="suitcase",
        name="ustrip",
        path="/ustrip/",
        audience=GROUP,
        key="family",
        listed=False,
        # ustrip has let any superuser in since it was built, so the site
        # admin never has to remember to add themself to `family` before
        # opening his own app. Declared here rather than left inside
        # ustrip, because F-13.4 found it as a disagreement: the door
        # opened for an admin and the portal showed them no card.
        admin_bypass=True,
        blurb="תכנון הטיול המשפחתי: התוכנית להיום, הציוד, ויומן התמונות.",
    ),
    App(
        slug="home",
        icon="house-lock",
        name="הבית",
        path="/home/",
        audience=PEOPLE,
        key="SECURITY_VIEWER_EMAILS",
        card_admin_only=True,
        blurb="מה קורה בבית, לקריאה בלבד.",
    ),
    App(
        slug="improv",
        icon="music-note-beamed",
        name="improv",
        path="/improv/",
        audience=EVERYONE,
        # Private to Avi until 2026-10-08, then opened to anyone who signs in
        # so people can try it and say what they think. Shared by its link
        # (https://babook.co.il/improv/, which has its own log in and sign up);
        # the portal card is for the owner alone, like the home app.
        listed=True,
        card_admin_only=True,
        blurb="תרגול אלתור בפסנתר.",
    ),
]

# Capabilities that exist on the site and are deliberately not on the portal.
# Listed rather than omitted, so that `test_every_installed_app_is_in_the_
# registry_or_deliberately_out` can tell "decided against" from "forgotten".
NOT_IN_THE_PORTAL = {
    # Avi listed five apps on 2026-09-21 and CrashTech was not one of them.
    # Built inside `app/` in 2026-06, before capabilities became apps.
    "crashtech",
    # The visit counter for Avi's own GitHub Pages sites (2026-10-17): a
    # snippet API plus a dashboard only he sees. Not an app for people.
    "counter",
    # The teachers' course site (2026-10-21): invitation only, reached by the
    # link Avi sends; its own door decides who is inside.
    "cohort",
    # The volunteer dental clinic (2026-10-26): a pilot on invented data,
    # entered by invitation or a patient link, never from a portal tile.
    "dentist",
    # Academia360 (2026-11-26): the pilot around ות״ת's program. Its public
    # side is open to everyone at /academia360/, its own front door; whether
    # it is an official app on the portal is Avi's call, not yet made.
    "academia360",
    # breakout (2026-11-26): paper escape rooms for teachers. Open to every
    # signed-in person at /breakout/, its own door; whether it is an official
    # app on the portal is Avi's call, not yet made.
    "breakout",
    # industry (2026-12-10): workforce planning, closed to all but people Avi
    # approves while it is built; reached at /industry/, its own door.
    "industry",
}

_BY_SLUG = {a.slug: a for a in APPS}


def _permitted_people(key):
    """The named list for a `PEOPLE` app, read fresh from settings.

    Fresh rather than cached at import, because the list is a deploy setting and
    a cached copy would need a restart to take effect, which is how somebody
    ends up still seeing a page they were removed from.

    The owner address rides along for the house specifically, matching what
    `security_views.permitted_emails` has always done: an empty list means one
    person, not everyone.
    """
    allowed = set(getattr(settings, key, []) or [])
    if key == "SECURITY_VIEWER_EMAILS":
        owner = getattr(settings, "SECURITY_OWNER_EMAIL", "")
        if owner:
            allowed.add(owner)
    return {e.strip().lower() for e in allowed if e and e.strip()}


def _holds_one_of(user, emails):
    """Whether this person holds one of these addresses.

    `User.email` is the usual answer, and it is not the only one: allauth may
    hold a *verified* address that differs from the User row, and somebody the
    owner deliberately added by that address is still that person. The house's
    own door has always read both, and F-13.4 found that the portal read only
    the first, so a person in exactly that position could open `/home` and
    never see a card for it. One rule now, and it is the more careful one.

    Unverified addresses are never enough: an address anybody can type is not
    an identity, and this list is what stands between strangers and a named
    family's cameras.
    """
    if not emails:
        return False
    if (user.email or "").strip().lower() in emails:
        return True
    try:
        from django.db.models.functions import Lower

        return (
            user.emailaddress_set.filter(verified=True)
            .annotate(lowered=Lower("email"))
            .filter(lowered__in=emails)
            .exists()
        )
    except Exception:  # noqa: BLE001 - allauth absent, or its schema differs
        return False


def _may(user, app):
    """The decision itself, for one person and one app.

    Every branch ends in an explicit answer and the function ends in False, so
    an audience kind nobody has implemented yet hides the app rather than
    showing it to everybody.
    """
    if not getattr(user, "is_authenticated", False):
        return False
    if app.admin_bypass and user.is_superuser:
        return True
    if app.audience == EVERYONE:
        return True
    if app.audience == GROUP:
        return user.groups.filter(name=app.key).exists()
    if app.audience == PEOPLE:
        return _holds_one_of(user, _permitted_people(app.key))
    return False


def visible_apps(user):
    """The apps this person has, in registry order. The portal renders these."""
    return [
        a for a in APPS
        if a.listed and _may(user, a) and (user.is_superuser or not a.card_admin_only)
    ]


def may_enter(user, slug):
    """Whether this person may open that app. An app's own door asks this.

    An unknown slug is False rather than an error: a door asking about
    something that is not in the registry is exactly the case that must not
    open.
    """
    app = _BY_SLUG.get(slug)
    return bool(app and _may(user, app))
