from datetime import timedelta

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


@shared_task
def block_inactive_users():
    month_ago = timezone.now() - timedelta(days=30)

    users = User.objects.filter(last_login__lt=month_ago, is_active=True)

    return users.update(is_active=False)
