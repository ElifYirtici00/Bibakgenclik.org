from django.apps import AppConfig

class HaritaAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'harita_app'

    def ready(self):
        import harita_app.signals