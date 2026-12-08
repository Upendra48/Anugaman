from django.test import SimpleTestCase
from django.urls import Resolver404, resolve


class ApiRoutingTests(SimpleTestCase):
    def test_root_url_serves_application_template(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/html', response['Content-Type'])
        self.assertContains(response, 'Anugaman')
        self.assertContains(response, 'loginForm')
        self.assertContains(response, 'auth-hero')
        self.assertContains(response, 'A clearer path through your')
        self.assertContains(response, 'Register here')
        self.assertNotContains(response, 'registerForm')
        self.assertContains(response, 'kanbanBoard')
        self.assertContains(response, 'createDialog')
        self.assertContains(response, 'name="resume"')
        self.assertContains(response, 'resumePreview')
        self.assertContains(response, 'id="userBox"')
        self.assertContains(response, 'id="logoutButton"')
        self.assertContains(response, 'API documentation')
        self.assertContains(response, 'Service health')

    def test_registration_page_contains_only_registration_form(self):
        response = self.client.get('/register/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'registerForm')
        self.assertContains(response, 'Already have an account?')
        self.assertNotContains(response, 'loginForm')

    def test_unversioned_auth_routes_are_available(self):
        self.assertEqual(resolve('/api/login/').view_name, 'login')
        self.assertEqual(resolve('/api/register/').view_name, 'register')
        self.assertEqual(resolve('/api/me/').view_name, 'current_user')

    def test_unversioned_resource_routes_are_available(self):
        self.assertEqual(resolve('/api/boards/').view_name, 'user_boards')
        self.assertEqual(
            resolve('/api/analytics/summary/').view_name,
            'dashboard-summary',
        )

    def test_unversioned_job_collection_and_detail_routes_are_available(self):
        self.assertEqual(resolve('/api/jobs/').view_name, 'get_jobs')
        self.assertEqual(
            resolve('/api/jobs/507f1f77bcf86cd799439011/').view_name,
            'get_job',
        )
        self.assertEqual(
            resolve('/api/jobs/507f1f77bcf86cd799439011/resume/').view_name,
            'get_job_resume',
        )
        self.assertEqual(
            resolve('/api/jobs/507f1f77bcf86cd799439011/move/').view_name,
            'move_job',
        )

    def test_legacy_versioned_routes_are_removed(self):
        for path in (
            '/api/v1/auth/register/',
            '/api/v1/boards/',
            '/api/v1/jobs/',
            '/api/v1/analytics/summary/',
        ):
            with self.subTest(path=path):
                with self.assertRaises(Resolver404):
                    resolve(path)

    def test_legacy_job_action_routes_are_removed(self):
        for path in (
            '/api/jobs/create/',
            '/api/jobs/507f1f77bcf86cd799439011/update/',
            '/api/jobs/507f1f77bcf86cd799439011/delete/',
        ):
            with self.subTest(path=path):
                with self.assertRaises(Resolver404):
                    resolve(path)

    def test_job_collection_and_detail_support_rest_methods(self):
        for method in ('get', 'post'):
            with self.subTest(method=method):
                response = getattr(self.client, method)('/api/jobs/')
                self.assertEqual(response.status_code, 401)

        for method in ('get', 'put', 'patch', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(
                    '/api/jobs/507f1f77bcf86cd799439011/'
                )
                self.assertEqual(response.status_code, 401)

        response = self.client.get(
            '/api/jobs/507f1f77bcf86cd799439011/resume/'
        )
        self.assertEqual(response.status_code, 401)

        response = self.client.post('/api/jobs/507f1f77bcf86cd799439011/')
        self.assertEqual(response.status_code, 405)

    def test_openapi_docs_endpoint_is_available(self):
        match = resolve('/api/docs/swagger/')
        self.assertEqual(match.view_name, 'schema-swagger-ui')
        response = self.client.get('/api/docs/swagger/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'swagger-ui')
