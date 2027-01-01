from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from materials.models import Course


@shared_task
def send_course_update_email(course_id):
    course = Course.objects.get(pk=course_id)
    emails = list(course.subscriptions.values_list("user__email", flat=True))

    for email in emails:
        send_mail(
            subject=f'Курс "{course.title}" обновлен',
            message=f'Материалы курса "{course.title}" обновлены',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
        )

    return len(emails)
