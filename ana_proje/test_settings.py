import os

from .settings import *  # noqa: F403

cluster_socket = os.getenv("BIBAK_TEST_PG_SOCKET")
if cluster_socket:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "postgres",
            "USER": os.getenv("BIBAK_TEST_PG_USER", os.environ.get("USER", "")),
            "HOST": cluster_socket,
            "PORT": "55432",
            "TEST": {"NAME": "bibak_isolated_test"},
        },
    }
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

TEST_RUNNER = "harita_app.test_runner.IsolatedTestRunner"
