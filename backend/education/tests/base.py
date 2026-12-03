from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from education.models import Course, StaffProfile, Tenant


class EducationTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.awesome = Tenant.objects.create(slug="awesome", name="어썸", contact_email="awesome@example.test")
        cls.hero = Tenant.objects.create(slug="hero", name="히어로", contact_email="hero@example.test")
        cls.awesome_course = Course.objects.create(tenant=cls.awesome, slug="intro", title="어썸 교육")
        cls.hero_course = Course.objects.create(tenant=cls.hero, slug="intro", title="히어로 교육")
        cls.staff = get_user_model().objects.create_user(username="awesome-operator", is_staff=True)
        StaffProfile.objects.create(user=cls.staff, tenant=cls.awesome)
        cls.staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="education",
            codename__in=["view_application", "change_application", "delete_application", "export_application"],
        ))
        cls.changelist = reverse("admin:education_application_changelist")
        cls.contact_date = timezone.localdate() + timedelta(days=1)

    def fields(self, name="테스트 신청자", contact_date=None):
        return {
            "name": name, "email": "applicant@example.test", "address": "예시로 10",
            "contact_date": contact_date or self.contact_date,
        }
