from django.conf import settings
from django.db import models


class Tenant(models.Model):
    slug = models.SlugField(max_length=48, unique=True)
    name = models.CharField(max_length=100)
    headline = models.CharField(max_length=140)
    home_intro = models.TextField()
    contact_email = models.EmailField()

    def __str__(self):
        return self.name


class StaffProfile(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "tenant"], name="unique_staff_tenant")]


class Course(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="courses")
    slug = models.SlugField(max_length=80)
    title = models.CharField(max_length=140, verbose_name="교육")
    summary = models.TextField()
    curriculum = models.JSONField(default=list, blank=True)
    image_url = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["tenant", "slug"], name="unique_tenant_course_slug")]

    def __str__(self):
        return f"{self.tenant.name} · {self.title}"


class Application(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "received", "접수"
        REVIEW = "review", "확인중"
        COMPLETE = "complete", "완료"

    course = models.ForeignKey(Course, on_delete=models.PROTECT, verbose_name="교육")
    name = models.CharField(max_length=80, verbose_name="이름")
    email = models.EmailField(verbose_name="이메일")
    address = models.CharField(max_length=255, verbose_name="주소")
    contact_date = models.DateField(verbose_name="연락 가능일")
    status = models.CharField(max_length=12, choices=Status, default=Status.RECEIVED, verbose_name="신청 상태")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="신청 시각")
    submission_key = models.UUIDField(null=True, editable=False)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "교육 신청"
        verbose_name_plural = "교육 신청"
        permissions = [("export_application", "Can export applications to Excel")]
        constraints = [models.UniqueConstraint(fields=["course", "submission_key"], name="unique_course_submission_key")]

    def __str__(self):
        return f"신청 #{self.pk}"


class SheetsExportConfig(models.Model):
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name="sheets_export")
    spreadsheet_id = models.CharField(max_length=128, unique=True)
    sheet_id = models.PositiveIntegerField()


class NoticeEmail(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "발송 예정"
        RETRY = "retry", "재시도 예정"
        SENT = "sent", "발송 완료"
        FAILED = "failed", "발송 실패"

    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="notice")
    scheduled_at = models.DateTimeField()
    next_attempt_at = models.DateTimeField()
    sent_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=Status, default=Status.PENDING)
    attempt_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=["status", "next_attempt_at"], name="notice_status_due")]
