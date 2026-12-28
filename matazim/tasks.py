"""Tasks on the year path: a step the student answers by handing in a file.

SPR-M.108, REQ-M.249. Lital, 2026-12-28 10:21: "אנחנו רוצים להכניס במסלול האישי
משימה. תכניס את זה אחרי 2 הדרכות של טינקרקאד תלת מימד ... התלמידים יצטרכו לעלות
קובץ והמוביל צריך לאשר".

A task is a `Submission` with `task_key` set. The student hands it in from
העבודות שלי, the leader reads it and approves it or returns it with words, as
with every hand-in (REQ-M.123), and the approval is the step's approval on the
path: there is no second "approve the step" button for it.

The wording of the task is a proposal waiting for Avi (she asked to consult
him); it is one string here and changing it changes every screen.
"""

TINKERCAD_TASK = "tinkercad_task"

TASKS = {
    TINKERCAD_TASK: {
        "key": TINKERCAD_TASK,
        "title": "משימת טינקרקאד",
        "month": "פברואר 2027",
        "text": (
            "עצבו בטינקרקאד חפץ שימושי משלכם, למשל מחזיק מפתחות עם השם שלכם, "
            "מעמד לטלפון או קופסה עם מכסה. השתמשו במה שלמדתם בשתי ההדרכות: "
            "צורות, חורים, יישור וקיבוץ. כשסיימתם, ייצאו את העיצוב כקובץ STL "
            "והעלו אותו כאן. המוביל/ה יבדוק/תבדוק ויאשר/תאשר."
        ),
    },
}


def task_for(raw):
    """The task a request names, or None. Only a key in `TASKS` counts."""
    return TASKS.get((raw or "").strip()[:40])
