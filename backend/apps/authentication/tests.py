import jwt
from bson import ObjectId
from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase
from unittest.mock import patch

from apps.authentication.jwt_utils import generate_access_token, generate_refresh_token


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


class TokenTypeTests(SimpleTestCase):
    def test_refresh_token_cannot_access_protected_endpoint(self):
        token = generate_refresh_token(ObjectId())

        response = self.client.get(
            '/api/me/',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(response.status_code, 401)

    @patch('apps.authentication.views.db')
    def test_refresh_endpoint_exchanges_refresh_token_for_access_token(self, mock_db):
        user_id = ObjectId()
        mock_db.__getitem__.return_value.find_one.return_value = {'_id': user_id}
        token = generate_refresh_token(user_id)

        response = self.client.post(
            '/api/token/refresh/',
            {'refresh_token': token},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        payload = jwt.decode(
            response.json()['access_token'],
            settings.JWT_SECRET_KEY,
            algorithms=['HS256'],
        )
        self.assertEqual(payload['type'], 'access')
        self.assertEqual(payload['user_id'], str(user_id))

    def test_refresh_endpoint_rejects_access_token(self):
        token = generate_access_token(ObjectId())

        response = self.client.post(
            '/api/token/refresh/',
            {'refresh_token': token},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 401)
