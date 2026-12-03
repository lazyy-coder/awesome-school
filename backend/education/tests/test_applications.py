from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.core.management import call_command
from django.utils import timezone

from education.models import Application, Course, NoticeEmail, Tenant
from education.services.applications import submit_application
from education.services.notices import notice_time

from .base import EducationTestCase


class ApplicationTests(EducationTestCase):
    def test_email_and_contact_date_validation(self):
        url = "/api/tenants/awesome/courses/intro/applications/"
        today = timezone.localdate()
        for name, value in [
            ("email", ""), ("email", "name@"), ("email", "name@example"),
            ("contact_date", ""), ("contact_date", "2027-02-30"),
            ("contact_date", today - timedelta(days=1)),
        ]:
            with self.subTest(field=name, value=value):
                response = self.client.post(url, {**self.fields(), name: value}, content_type="application/json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(name, response.json())
        self.assertFalse(Application.objects.exists())
        self.assertFalse(NoticeEmail.objects.exists())
        response = self.client.post(url, self.fields(contact_date=today), content_type="application/json")
        self.assertEqual(response.status_code, 201)

    def test_seed_reuses_school_courses_and_preserves_legacy_applications(self):
        legacy = Tenant.objects.create(slug="moa", name="기존 데모")
        course = Course.objects.create(tenant=legacy, slug="intro", title="기존 교육")
        receipt = submit_application(course, self.fields())
        for _ in range(2):
            call_command("seed_demo", content_only=True, verbosity=0)
        self.assertEqual(set(self.awesome.courses.exclude(slug="intro").values_list("slug", flat=True)),
                         {"moa", "ieum"})
        self.assertTrue(self.hero.courses.filter(slug="observation").exists())
        self.assertEqual(Application.objects.get(pk=receipt.pk).course.tenant_id, legacy.pk)

    def test_public_application_validation_and_atomic_notice(self):
        for tenant, name in [("awesome", "어썸 교육"), ("hero", "히어로 교육")]:
            response = self.client.get(f"/api/tenants/{tenant}/courses/intro/")
            self.assertEqual(response.json()["title"], name)

        url = "/api/tenants/awesome/courses/intro/applications/"
        self.assertEqual(self.client.post(
            url, self.fields(contact_date=timezone.localdate() - timedelta(days=1)),
            content_type="application/json",
        ).status_code, 400)
        self.assertEqual(Application.objects.count(), 0)

        with patch("education.services.applications.NoticeEmail.objects.create", side_effect=RuntimeError("test rollback")):
            with self.assertRaises(RuntimeError):
                submit_application(self.awesome_course, self.fields())
        self.assertEqual(Application.objects.count(), 0)

        response = self.client.post(url, self.fields(), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        application = Application.objects.get()
        self.assertEqual(application.course, self.awesome_course)
        self.assertEqual(application.notice.scheduled_at, notice_time(self.contact_date))

    def test_retried_application_uses_original_receipt_per_course(self):
        headers = {"Idempotency-Key": str(uuid4())}

        def submit(tenant, fields):
            return self.client.post(
                f"/api/tenants/{tenant}/courses/intro/applications/",
                fields, content_type="application/json", headers=headers,
            )

        first = submit("awesome", self.fields())
        self.assertEqual(first.status_code, 201)
        retry = submit("awesome", {})
        self.assertEqual(retry.status_code, 201)
        self.assertEqual(retry.json(), first.json())
        self.assertNotEqual(submit("hero", self.fields()).json(), first.json())
        self.assertEqual(Application.objects.count(), 2)
        self.assertEqual(NoticeEmail.objects.count(), 2)
