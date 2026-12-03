from datetime import timedelta

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse

from education.models import Application, Course, NoticeEmail, StaffProfile, Tenant
from education.services.applications import submit_application
from education.services.notices import notice_time

from .base import EducationTestCase


class StaffAccessTests(EducationTestCase):
    @override_settings(SCHOOL_DOMAINS={"awesome.localhost": "awesome", "hero.localhost": "hero",
                                      "other.localhost": "other"},
                       ALLOWED_HOSTS=["testserver", "awesome.localhost", "hero.localhost", "other.localhost"])
    def test_multi_service_operator_only_sees_applications_for_requested_assignment(self):
        for _ in range(2):
            call_command("create_operator", "hero", self.staff.username, "--assign-existing")
        self.assertCountEqual(StaffProfile.objects.filter(user=self.staff).values_list("tenant_id", flat=True),
                              [self.awesome.pk, self.hero.pk])
        other = Tenant.objects.create(slug="other", name="다른 서비스")
        other_course = Course.objects.create(tenant=other, slug="intro", title="외부 교육")
        awesome = submit_application(self.awesome_course, self.fields("어썸 신청자"))
        hero = submit_application(self.hero_course, self.fields("히어로 신청자"))
        external = submit_application(other_course, self.fields("외부 신청자"))

        self.client.force_login(self.staff)
        for service, own, sibling in [("awesome", awesome, hero), ("hero", hero, awesome)]:
            with self.subTest(service=service):
                api = self.client.get(f"/api/tenants/{service}/applications/")
                self.assertEqual(api.status_code, 200)
                self.assertEqual([row["id"] for row in api.json()["results"]], [own.pk])
                domain = {"HTTP_HOST": f"{service}.localhost"}
                listing = self.client.get(self.changelist, **domain)
                self.assertContains(listing, own.name)
                self.assertNotContains(listing, sibling.name)
                self.assertNotContains(listing, external.name)
                change = reverse("admin:education_application_change", args=[sibling.pk])
                self.assertNotContains(self.client.get(change, follow=True, **domain), sibling.name)

        self.assertEqual(self.client.get("/api/tenants/other/applications/").status_code, 404)
        self.assertEqual(self.client.get(self.changelist, HTTP_HOST="other.localhost").status_code, 403)
        self.assertEqual(self.client.get(self.changelist).status_code, 403)
        StaffProfile.objects.filter(user=self.staff, tenant=self.hero).delete()
        self.assertEqual(self.client.get("/api/tenants/hero/applications/").status_code, 404)
        self.assertEqual(self.client.get(self.changelist, HTTP_HOST="hero.localhost").status_code, 403)

    def test_duplicate_service_assignment_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            StaffProfile.objects.create(user=self.staff, tenant=self.awesome)

    def test_admin_and_api_scope(self):
        allowed = submit_application(self.awesome_course, self.fields("어썸 신청자"))
        blocked = submit_application(self.hero_course, self.fields("히어로 신청자"))
        own_api = "/api/tenants/awesome/applications/"
        self.assertEqual(self.client.get(own_api).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual([item["id"] for item in self.client.get(own_api).json()["results"]], [allowed.pk])
        self.assertEqual(self.client.get("/api/tenants/hero/applications/").status_code, 404)

        self.assertContains(self.client.get(self.changelist), "어썸 신청자")
        self.assertNotContains(self.client.get(self.changelist), "히어로 신청자")
        blocked_delete = reverse("admin:education_application_delete", args=[blocked.pk])
        self.assertNotContains(self.client.get(blocked_delete, follow=True), "히어로 신청자")
        self.client.post(blocked_delete, {"post": "yes"})
        self.assertTrue(Application.objects.filter(pk=blocked.pk).exists())

        self.client.post(self.changelist, {
            "action": "delete_selected", "_selected_action": [blocked.pk], "post": "yes",
        })
        self.assertTrue(Application.objects.filter(pk=blocked.pk).exists())

        allowed_delete = reverse("admin:education_application_delete", args=[allowed.pk])
        self.assertEqual(self.client.post(allowed_delete, {"post": "yes"}).status_code, 302)
        self.assertFalse(Application.objects.filter(pk=allowed.pk).exists())
        self.assertFalse(NoticeEmail.objects.filter(application_id=allowed.pk).exists())

    def test_admin_edit_keeps_course_and_reschedules_unsent_notice(self):
        application = submit_application(self.awesome_course, self.fields())
        self.client.force_login(self.staff)
        url = reverse("admin:education_application_change", args=[application.pk])
        new_date = self.contact_date + timedelta(days=1)
        response = self.client.post(url, {
            **self.fields(contact_date=new_date), "status": Application.Status.REVIEW,
            "course": self.hero_course.pk, "_save": "1",
        })
        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.course, self.awesome_course)
        self.assertEqual(application.status, Application.Status.REVIEW)
        self.assertEqual(application.notice.scheduled_at, notice_time(new_date))
