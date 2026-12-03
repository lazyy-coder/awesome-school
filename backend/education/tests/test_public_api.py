from django.test import Client, override_settings

from education.models import Application

from .base import EducationTestCase


class PublicAPITests(EducationTestCase):
    def test_public_tenant_list_and_detail_fields(self):
        tenants = self.client.get("/api/tenants/").json()
        self.assertEqual([tenant["slug"] for tenant in tenants], ["awesome", "hero"])
        self.assertNotIn("contact_email", tenants[0])
        self.assertEqual(self.client.get("/api/tenants/awesome/").json(),
                         {**tenants[0], "contact_email": self.awesome.contact_email})

    def test_course_list_distinguishes_empty_school_from_missing_school(self):
        url = "/api/tenants/awesome/courses/"
        self.assertEqual([course["title"] for course in self.client.get(url).json()], ["어썸 교육"])
        self.awesome_course.delete()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
        self.assertEqual(self.client.get("/api/tenants/missing/courses/").status_code, 404)

    @override_settings(SCHOOL_DOMAINS={"awesome.localhost": "awesome", "hero.localhost": "hero"},
                       ALLOWED_HOSTS=["awesome.localhost", "hero.localhost"])
    def test_public_domains_scope_lists_detail_submission_and_admin(self):
        awesome = Client(HTTP_HOST="awesome.localhost:8080")
        hero = Client(HTTP_HOST="hero.localhost")
        self.assertEqual([t["slug"] for t in awesome.get("/api/tenants/").json()], ["awesome"])
        self.assertEqual([t["slug"] for t in hero.get("/api/tenants/").json()], ["hero"])
        self.assertEqual(hero.get("/api/tenants/awesome/courses/intro/").status_code, 404)
        self.assertEqual(awesome.post("/api/tenants/hero/courses/intro/applications/",
                                     self.fields(), content_type="application/json").status_code, 404)
        self.assertFalse(Application.objects.exists())
        hero.force_login(self.staff)
        self.assertEqual(hero.get(self.changelist).status_code, 403)
        awesome.force_login(self.staff)
        self.assertEqual(awesome.get(self.changelist).status_code, 200)
