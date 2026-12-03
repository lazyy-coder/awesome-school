import logging
from datetime import datetime, time, timedelta
from smtplib import SMTPException
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone

from education.models import NoticeEmail

SEOUL = ZoneInfo("Asia/Seoul")
MAX_ATTEMPTS = 3
logger = logging.getLogger(__name__)


def notice_time(contact_date):
    return datetime.combine(contact_date, time(10), tzinfo=SEOUL)


def reschedule_notice(application):
    scheduled = notice_time(application.contact_date)
    NoticeEmail.objects.filter(application=application, sent_at__isnull=True).update(
        scheduled_at=scheduled,
        next_attempt_at=scheduled,
        attempt_count=0,
        status=NoticeEmail.Status.PENDING,
    )


@transaction.atomic
def send_next_notice(cutoff):
    notice = (
        NoticeEmail.objects.select_for_update(skip_locked=True, of=("self",))
        .filter(status__in=[NoticeEmail.Status.PENDING, NoticeEmail.Status.RETRY], next_attempt_at__lte=cutoff)
        .select_related("application__course__tenant")
        .order_by("next_attempt_at", "pk")
        .first()
    )
    if notice is None:
        return None

    application = notice.application
    tenant = application.course.tenant
    message = EmailMessage(
        subject=f"[{tenant.name}] 교육 신청 안내",
        body=(
            f"{application.name}님, 안녕하세요.\n"
            f"{application.course.title} 신청에 관해 안내드립니다.\n"
            f"선택하신 연락 가능일은 {application.contact_date}입니다.\n"
            f"문의는 {tenant.contact_email}로 보내 주세요."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[application.email],
        reply_to=[tenant.contact_email],
    )
    notice.attempt_count += 1
    try:
        if message.send() != 1:
            raise RuntimeError("Mail backend did not accept the message.")
    except (OSError, SMTPException, RuntimeError) as error:
        logger.warning("Notice %s attempt %s failed (%s)", notice.pk, notice.attempt_count, type(error).__name__)
        if notice.attempt_count >= MAX_ATTEMPTS:
            notice.status = NoticeEmail.Status.FAILED
        else:
            notice.status = NoticeEmail.Status.RETRY
            notice.next_attempt_at = timezone.now() + timedelta(minutes=15)
    else:
        notice.status = NoticeEmail.Status.SENT
        notice.sent_at = timezone.now()
    notice.save(update_fields=["status", "sent_at", "attempt_count", "next_attempt_at"])
    return notice.status
