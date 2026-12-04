from django.core.cache import cache
from django.test import SimpleTestCase


class LoginRateLimitCacheTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_login_throttle_works_with_local_cache(self):
        responses = [
            self.client.post('/api/login/', {})
            for _ in range(11)
        ]

        self.assertEqual(
            [response.status_code for response in responses],
            [400] * 10 + [429],
        )
