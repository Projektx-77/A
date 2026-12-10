from django.apps import AppConfig


class BooksConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'glawnoe'


class GlawnoeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'glawnoe'
    verbose_name = "Завод"

    def ready(self):
        import glawnoe.signals  # путь до signals.py



