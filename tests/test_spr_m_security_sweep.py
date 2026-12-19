"""Daily security sweep findings for matazim (2026-12-19).

The two places a member hands a file in (the entrance task, open to anyone who
signs up, and a work submission) took a file of any size into the private
disk, and the entrance task read it whole into memory to measure it. Both now
refuse a file over MAX_UPLOAD_MB and say so; nothing is stored.
"""

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

PASSWORD = "sweep-m-pass-5521"


def _user(email, name):
    from app.models import UserProfile

    user = User.objects.create_user(username=email, email=email, password=PASSWORD)
    UserProfile.objects.update_or_create(user=user, defaults={"display_name": name})
    return user


@pytest.fixture
def small_cap(monkeypatch):
    from matazim import entrance_views, submission_views

    monkeypatch.setattr(entrance_views, "MAX_UPLOAD_BYTES", 1024)
    monkeypatch.setattr(submission_views, "MAX_UPLOAD_BYTES", 1024)


def test_the_cap_is_fifty_mb():
    from matazim import entrance_views, submission_views

    assert entrance_views.MAX_UPLOAD_BYTES == 50 * 1024 * 1024
    assert submission_views.MAX_UPLOAD_BYTES == entrance_views.MAX_UPLOAD_BYTES


def test_an_oversized_entrance_file_is_refused_and_not_stored(client, db, small_cap):
    from matazim.models import EntranceAttempt
    from matazim.targets import sync_bank

    sync_bank()
    user = _user("fresh@example.com", "דנה")
    client.force_login(user)
    client.get(reverse("matazim:test_task"))
    response = client.post(reverse("matazim:test_task"),
                           {"model_file": SimpleUploadedFile("big.png", b"x" * 2048)})
    assert response.status_code == 413
    assert "הקובץ גדול מדי" in response.content.decode()
    attempt = EntranceAttempt.objects.get(member__user=user)
    assert attempt.submitted_at is None and not attempt.model_file


def test_an_oversized_work_file_is_refused_and_not_stored(client, db, small_cap):
    from matazim.models import Institution, Leader, MemberProfile, Student, Submission

    manager = _user("naomi@example.com", "נעמי")
    leader = Leader.objects.create(user=_user("noa@example.com", "נעה"),
                                   institution=Institution.objects.create(name="בית ספר"),
                                   approved_at=timezone.now())
    kid = _user("kid@example.com", "יובל")
    MemberProfile.objects.update_or_create(user=kid, defaults={
        "entrance_test_passed_at": timezone.now(), "birth_year": timezone.now().year - 14,
        "guardian_consent_at": timezone.now(), "welcome_accepted_at": timezone.now()})
    Student.objects.create(user=kid, leader=leader, status=Student.IN_TRAINING)
    assert manager.pk
    client.force_login(kid)
    response = client.post(reverse("matazim:my_work"), {
        "title": "המבוך", "about": "", "link": "",
        "work_file": SimpleUploadedFile("big.stl", b"x" * 2048)})
    assert "הקובץ גדול מדי" in response.content.decode()
    assert not Submission.objects.exists()
    # a small file still goes in
    client.post(reverse("matazim:my_work"), {
        "title": "המבוך", "about": "", "link": "",
        "work_file": SimpleUploadedFile("small.stl", b"x" * 100)})
    assert Submission.objects.count() == 1
