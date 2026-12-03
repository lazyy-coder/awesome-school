from django.db import transaction

from education.models import Application, NoticeEmail

from .notices import notice_time


@transaction.atomic
def submit_application(course, fields, submission_key=None):
    if submission_key is None:
        application = Application.objects.create(course=course, **fields)
    else:
        application, created = Application.objects.get_or_create(
            course=course, submission_key=submission_key, defaults=fields,
        )
        if not created:
            return application
    scheduled = notice_time(application.contact_date)
    NoticeEmail.objects.create(application=application, scheduled_at=scheduled, next_attempt_at=scheduled)
    return application
