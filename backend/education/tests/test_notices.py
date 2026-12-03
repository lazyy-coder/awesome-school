from datetime import timedelta
from smtplib import SMTPException
from unittest.mock import patch

from django.core import mail
from django.test import override_settings

from education.models import NoticeEmail
from education.services.applications import submit_application
from education.services.notices import send_next_notice

from .base import EducationTestCase


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class NoticeTests(EducationTestCase):
    def test_mail_is_due_then_retries_and_records_success(self):
        application = submit_application(self.awesome_course, self.fields())
        schedule = application.notice.scheduled_at
        self.assertIsNone(send_next_notice(schedule - timedelta(seconds=1)))
        with patch("education.services.notices.EmailMessage.send", side_effect=SMTPException("test")):
            self.assertEqual(send_next_notice(schedule), NoticeEmail.Status.RETRY)
        application.notice.refresh_from_db()
        self.assertEqual(application.notice.attempt_count, 1)
        self.assertEqual(send_next_notice(application.notice.next_attempt_at), NoticeEmail.Status.SENT)
        self.assertIsNone(send_next_notice(schedule + timedelta(days=1)))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["applicant@example.test"])
        self.assertEqual(mail.outbox[0].reply_to, [self.awesome.contact_email])
