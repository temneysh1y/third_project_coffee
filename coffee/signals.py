# coffee/signals.py
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Profile
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Создает профиль при регистрации пользователя.
    Использует get_or_create — безопасно при возможных дублях.
    """
    if created:
        profile, created_flag = Profile.objects.get_or_create(user=instance)
        if created_flag:
            logger.info(f"Создан профиль для пользователя {instance.username}")
        else:
            logger.warning(f"Профиль уже существовал для пользователя {instance.username}")
