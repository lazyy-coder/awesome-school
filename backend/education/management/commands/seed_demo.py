from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from education.models import Course, StaffProfile, Tenant

DEMO = [
    (
        "awesome", "어썸스쿨", "신청할 수 있는 교육",
        "관심 있는 교육을 고르고, 커리큘럼을 살펴본 뒤 신청해 주세요.",
        [
            ("moa", "모아", "관찰한 것을 모아 나만의 아이디어를 만드는 워크숍입니다.",
             ["주변 관찰하기", "아이디어 모으기", "발표와 피드백"]),
            ("ieum", "이음", "동료의 아이디어를 연결해 팀의 문제를 해결하는 교육입니다.",
             ["서로의 생각 듣기", "아이디어 연결하기", "팀 실험 설계"]),
        ],
    ),
    (
        "hero", "히어로스쿨", "오늘의 관찰 탐험",
        "작은 히어로들과 함께 관찰하고 발견해요.",
        [
            ("observation", "관찰 탐정단", "눈으로 확인한 사실과 짐작을 구분해 봐요.",
             ["탐험 친구 만나기", "관찰한 사실 고르기"]),
        ],
    ),
]


class Command(BaseCommand):
    help = "Set up two sample institutions and development-only staff accounts."

    def add_arguments(self, parser):
        parser.add_argument("--password")
        parser.add_argument("--content-only", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        content_only = options["content_only"]
        if not content_only and (not settings.DEBUG or not options["password"]):
            raise CommandError("Use --content-only or set local debug mode and pass --password.")

        group, _ = Group.objects.get_or_create(name="교육 운영자")
        group.permissions.set(Permission.objects.filter(
            content_type__app_label="education",
            codename__in=["view_application", "change_application", "delete_application", "export_application"],
        ))
        for slug, name, headline, intro, courses in DEMO:
            tenant, _ = Tenant.objects.update_or_create(slug=slug, defaults={
                "name": name, "headline": headline, "home_intro": intro, "contact_email": f"{slug}@example.test",
            })
            for course_slug, title, summary, curriculum in courses:
                Course.objects.update_or_create(tenant=tenant, slug=course_slug, defaults={
                    "title": title, "summary": summary, "curriculum": curriculum,
                    "image_url": "/workshop.jpg" if course_slug == "moa" else "",
                })
            if content_only:
                continue
            user, created = get_user_model().objects.get_or_create(username=f"{slug}-staff", defaults={"is_staff": True})
            if created:
                user.set_password(options["password"])
                user.save(update_fields=["password"])
            user.groups.add(group)
            StaffProfile.objects.get_or_create(user=user, tenant=tenant)
        summary = "기관 2곳의 예시 교육을 준비했습니다." if content_only else "기관 2곳과 운영자 계정을 준비했습니다."
        self.stdout.write(self.style.SUCCESS(summary))
