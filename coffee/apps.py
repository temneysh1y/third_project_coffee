# coffee/apps.py
from django.apps import AppConfig

class CoffeeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'coffee'

    def ready(self):
        # импортируем signals, чтобы они зарегистрировались при старте
        import coffee.signals  # noqa: F401
