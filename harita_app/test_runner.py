from tempfile import TemporaryDirectory

from django.test import override_settings
from django.test.runner import DiscoverRunner


class IsolatedTestRunner(DiscoverRunner):
    def run_tests(self, test_labels, **kwargs):
        # Django switches to locmem during test setup. Route ordinary sends to
        # the console and retain explicit per-test overrides for outbox assertions.
        with TemporaryDirectory(prefix="bibak-test-media-") as media_root:
            self.media_root = media_root
            return super().run_tests(test_labels, **kwargs)

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self.isolation = override_settings(
            MEDIA_ROOT=self.media_root,
            EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend",
        )
        self.isolation.enable()

    def teardown_test_environment(self, **kwargs):
        self.isolation.disable()
        super().teardown_test_environment(**kwargs)
