import json
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.models import Permission
from django.test import Client, override_settings
from django.urls import reverse
from openpyxl import load_workbook

from education.models import Application, StaffProfile
from education.services.applications import submit_application

from .base import EducationTestCase


class AdminExportTests(EducationTestCase):
    def test_excel_download_uses_school_filter_and_literal_cells(self):
        item = submit_application(self.awesome_course, self.fields("=SAMPLE"))
        completed = submit_application(self.awesome_course, self.fields("어썸 완료"))
        Application.objects.filter(pk=completed.pk).update(status=Application.Status.COMPLETE)
        submit_application(self.hero_course, self.fields("히어로 신청자"))
        self.client.force_login(self.staff)

        def download(status):
            response = self.client.post(self.changelist + f"?status__exact={status}", {"_export": "1"})
            self.assertEqual(response.status_code, 200)
            self.assertIn("awesome-applications-", response["Content-Disposition"])
            self.assertIn(".xlsx", response["Content-Disposition"])
            self.assertEqual(response["Content-Type"],
                             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            return load_workbook(BytesIO(b"".join(response.streaming_content))).active

        sheet = download("received")
        self.assertEqual(list(sheet.values), [
            ("신청 번호", "교육", "이름", "이메일", "연락 가능일", "신청 상태"),
            (item.pk, self.awesome_course.title, "=SAMPLE", item.email, sheet["E2"].value, "접수"),
        ])
        self.assertEqual(sheet["E2"].value.date(), self.contact_date)
        self.assertEqual(sheet["C2"].data_type, "s")
        self.assertEqual(download("review").max_row, 1)

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        self.assertEqual(client.post(self.changelist, {"_export": "1"}).status_code, 403)
        self.staff.user_permissions.remove(Permission.objects.get(codename="export_application"))
        self.assertEqual(self.client.post(self.changelist, {"_export": "1"}).status_code, 403)

    @override_settings(GOOGLE_OAUTH_CLIENT_ID="test-id", GOOGLE_OAUTH_CLIENT_SECRET="test-secret", DEBUG=True,
                       SCHOOL_DOMAINS={"awesome.localhost": "awesome"}, ALLOWED_HOSTS=["awesome.localhost"])
    def test_google_sheet_oauth_and_scoped_filtered_create(self):
        StaffProfile.objects.create(user=self.staff, tenant=self.hero)
        client = Client(HTTP_HOST="awesome.localhost:8080")
        client.force_login(self.staff)
        item = submit_application(self.awesome_course, self.fields("=SAMPLE"))
        hidden = submit_application(self.awesome_course, self.fields("완료"))
        Application.objects.filter(pk=hidden.pk).update(status=Application.Status.COMPLETE)
        submit_application(self.hero_course, self.fields("다른 학교"))
        start = client.post(self.changelist + "?status__exact=received", {"_google": "1"})
        params = parse_qs(urlsplit(start.url).query)
        self.assertEqual(params["redirect_uri"], ["http://localhost:8080/oauth/google/awesome/"])
        self.assertEqual(params["scope"], ["https://www.googleapis.com/auth/drive.file"])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        callback = reverse("admin:education_google_callback")
        data = {"code": "authorization-code", "state": params["state"][0]}
        with patch("education.google_sheets.post_google",
                   side_effect=[{"access_token": "token"}, {"spreadsheetId": "test-id"}]) as post:
            client.get(callback, {**data, "state": "wrong"})
            post.assert_not_called()
            result = client.get(callback, {**data, "status__exact": "complete"})
            self.assertEqual(result.url, "https://docs.google.com/spreadsheets/d/test-id/edit")
            client.get(callback, data)
            self.assertEqual(post.call_count, 2)
        exchange = parse_qs(post.call_args_list[0].args[2])
        self.assertEqual(exchange["redirect_uri"], params["redirect_uri"])
        self.assertIn("code_verifier", exchange)
        body = json.loads(post.call_args_list[1].args[2])
        rows = body["sheets"][0]["data"][0]["rowData"]
        self.assertEqual(len(rows), 2)
        self.assertEqual([c["userEnteredValue"]["stringValue"] for c in rows[1]["values"]],
                         [str(item.pk), item.course.title, "=SAMPLE", item.email, str(item.contact_date), "접수"])

    @override_settings(GOOGLE_OAUTH_CLIENT_ID="", GOOGLE_OAUTH_CLIENT_SECRET="")
    def test_google_setup_cancellation_and_permission_recheck(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(self.changelist), "연결 설정 필요")
        self.assertContains(self.client.post(self.changelist, {"_google": "1"}, follow=True), "등록해 주세요")
        with self.settings(GOOGLE_OAUTH_CLIENT_ID="client", GOOGLE_OAUTH_CLIENT_SECRET="secret"):
            url = self.changelist + "?status__exact=received"
            callback = reverse("admin:education_google_callback")
            start = self.client.post(url, {"_google": "1"})
            state = parse_qs(urlsplit(start.url).query)["state"][0]
            self.assertEqual(self.client.get(callback, {"state": state, "error": "access_denied"}).url, url)
            start = self.client.post(url, {"_google": "1"})
            state = parse_qs(urlsplit(start.url).query)["state"][0]
            self.staff.user_permissions.remove(Permission.objects.get(codename="export_application"))
            self.assertEqual(self.client.get(callback, {"state": state, "code": "x"}).status_code, 403)
            self.assertEqual(self.client.post(url, {"_google": "1"}).status_code, 403)
