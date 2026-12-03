from urllib.parse import urlsplit

from django.contrib.auth.models import Permission
from django.test import override_settings
from django.urls import reverse

from education.models import Application, StaffProfile
from education.services.applications import submit_application

from .base import EducationTestCase


@override_settings(SCHOOL_DOMAINS={"awesome.localhost": "awesome", "hero.localhost": "hero"},
                   ALLOWED_HOSTS=["awesome.localhost", "hero.localhost"])
class ApplicationPermissionTests(EducationTestCase):
    api = "/api/tenants/awesome/applications/"

    def setUp(self):
        self.client.defaults["HTTP_HOST"] = "awesome.localhost"
        self.client.force_login(self.staff)
        self.item = submit_application(self.awesome_course, self.fields())
        self.change_url = reverse("admin:education_application_change", args=[self.item.pk])
        self.delete_url = reverse("admin:education_application_delete", args=[self.item.pk])

    def set_permissions(self, *codenames):
        self.staff.user_permissions.set(Permission.objects.filter(
            content_type__app_label="education", content_type__model="application", codename__in=codenames,
        ))

    def test_service_assignment_alone_grants_no_application_access(self):
        self.set_permissions()
        for url in (self.api, self.changelist, self.change_url):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_view_only_can_read_but_cannot_edit_or_delete(self):
        self.set_permissions("view_application")
        self.assertEqual([row["id"] for row in self.client.get(self.api).json()["results"]], [self.item.pk])
        self.assertContains(self.client.get(self.changelist), self.item.name)
        self.assertContains(self.client.get(self.change_url), self.item.name)
        edit = {**self.fields(), "status": Application.Status.COMPLETE, "_save": "1"}
        self.assertEqual(self.client.post(self.change_url, edit).status_code, 403)
        self.assertEqual(self.client.post(self.delete_url, {"post": "yes"}).status_code, 403)
        self.client.post(self.changelist, {
            "action": "delete_selected", "_selected_action": self.item.pk, "post": "yes",
        })
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Application.Status.RECEIVED)

    def test_change_only_can_edit_in_admin_but_cannot_read_list_api_or_delete(self):
        self.set_permissions("change_application")
        self.assertEqual(self.client.get(self.api).status_code, 403)
        self.assertContains(self.client.get(self.changelist), self.item.name)
        edit = {**self.fields(), "status": Application.Status.REVIEW, "_save": "1"}
        self.assertRedirects(self.client.post(self.change_url, edit), self.changelist)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Application.Status.REVIEW)
        self.assertEqual(self.client.post(self.delete_url, {"post": "yes"}).status_code, 403)

    def test_delete_only_can_delete_an_assigned_application_by_id(self):
        self.set_permissions("delete_application")
        self.assertEqual(self.client.get(self.api).status_code, 403)
        self.assertEqual(self.client.get(self.changelist).status_code, 403)
        self.assertEqual(self.client.post(self.delete_url, {"post": "yes"}).status_code, 302)
        self.assertFalse(Application.objects.filter(pk=self.item.pk).exists())

    @override_settings(GOOGLE_OAUTH_CLIENT_ID="test-id", GOOGLE_OAUTH_CLIENT_SECRET="test-secret")
    def test_excel_and_google_exports_require_export_and_admin_read_access(self):
        for permissions, allowed in [
            (("export_application",), False),
            (("view_application",), False),
            (("change_application",), False),
            (("view_application", "export_application"), True),
            (("change_application", "export_application"), True),
        ]:
            with self.subTest(permissions=permissions):
                self.set_permissions(*permissions)
                excel = self.client.post(self.changelist, {"_export": "1"})
                google = self.client.post(self.changelist, {"_google": "1"})
                if allowed:
                    self.assertEqual(excel.status_code, 200)
                    self.assertIn(".xlsx", excel["Content-Disposition"])
                    self.assertTrue(b"".join(excel.streaming_content).startswith(b"PK"))
                    self.assertEqual(google.status_code, 302)
                    self.assertEqual(urlsplit(google.url).hostname, "accounts.google.com")
                else:
                    self.assertEqual(excel.status_code, 403)
                    self.assertEqual(google.status_code, 403)

    def test_admin_add_is_disabled_even_with_add_permission(self):
        self.set_permissions("add_application", "view_application")
        url = reverse("admin:education_application_add")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, self.fields()).status_code, 403)
        self.assertEqual(Application.objects.count(), 1)

    def test_revoking_assignment_blocks_all_operations_despite_model_permissions(self):
        StaffProfile.objects.create(user=self.staff, tenant=self.hero)
        StaffProfile.objects.filter(user=self.staff, tenant=self.awesome).delete()
        self.assertEqual(self.client.get(self.api).status_code, 404)
        self.assertEqual(self.client.get(self.changelist).status_code, 403)
        for url, data in [
            (self.change_url, {**self.fields(), "status": Application.Status.REVIEW, "_save": "1"}),
            (self.delete_url, {"post": "yes"}),
            (self.changelist, {"_export": "1"}),
            (self.changelist, {"_google": "1"}),
        ]:
            with self.subTest(url=url, action=list(data)):
                self.assertEqual(self.client.post(url, data).status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Application.Status.RECEIVED)
