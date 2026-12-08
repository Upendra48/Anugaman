from unittest.mock import patch

from bson import ObjectId
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from apps.authentication.jwt_utils import generate_access_token
from apps.jobs.services import format_job, get_job_resume
from services.validators import MAX_RESUME_SIZE, validate_resume_pdf


class ResumeValidationTests(SimpleTestCase):
    def test_resume_is_optional_and_accepts_a_pdf_signature(self):
        uploaded_file = SimpleUploadedFile(
            'resume.pdf',
            b'%PDF-1.7\nresume',
            content_type='application/pdf',
        )

        self.assertIsNone(validate_resume_pdf(None))
        self.assertIsNone(validate_resume_pdf(uploaded_file))
        self.assertEqual(uploaded_file.tell(), 0)

    def test_resume_rejects_non_pdf_extension_and_signature(self):
        wrong_extension = SimpleUploadedFile('resume.txt', b'%PDF-1.7')
        invalid_signature = SimpleUploadedFile('resume.pdf', b'not a pdf')

        self.assertEqual(
            validate_resume_pdf(wrong_extension),
            'Resume must be a PDF file.',
        )
        self.assertEqual(
            validate_resume_pdf(invalid_signature),
            'The uploaded file does not appear to be a PDF.',
        )

    def test_resume_rejects_files_over_the_size_limit(self):
        uploaded_file = SimpleUploadedFile(
            'resume.pdf',
            b'%PDF-' + b'x' * MAX_RESUME_SIZE,
        )

        self.assertEqual(
            validate_resume_pdf(uploaded_file),
            'Resume PDF must be 5 MiB or smaller.',
        )


class ResumeApiTests(SimpleTestCase):
    user_id = ObjectId('507f1f77bcf86cd799439011')
    job_id = '507f1f77bcf86cd799439012'

    def setUp(self):
        self.authorization = {
            'HTTP_AUTHORIZATION': f'Bearer {generate_access_token(self.user_id)}',
        }

    @patch('apps.authentication.middleware.users_collection.find_one')
    @patch('apps.jobs.views.create_job')
    def test_create_job_accepts_an_optional_pdf_upload(
        self, create_job, find_user
    ):
        find_user.return_value = {'_id': self.user_id}
        create_job.return_value = {'_id': self.job_id, 'has_resume': True}
        pdf_content = b'%PDF-1.7\nresume'
        uploaded_file = SimpleUploadedFile(
            'resume.pdf',
            pdf_content,
            content_type='application/pdf',
        )

        response = self.client.post(
            '/api/jobs/',
            {
                'title': 'Engineer',
                'company': 'Example Co',
                'column_id': '507f1f77bcf86cd799439013',
                'resume': uploaded_file,
            },
            **self.authorization,
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(create_job.call_args.args[2], pdf_content)

    @patch('apps.authentication.middleware.users_collection.find_one')
    @patch('apps.jobs.views.create_job')
    def test_create_job_rejects_invalid_pdf_before_storage(
        self, create_job, find_user
    ):
        find_user.return_value = {'_id': self.user_id}
        uploaded_file = SimpleUploadedFile('resume.pdf', b'not a PDF')

        response = self.client.post(
            '/api/jobs/',
            {
                'title': 'Engineer',
                'company': 'Example Co',
                'column_id': '507f1f77bcf86cd799439013',
                'resume': uploaded_file,
            },
            **self.authorization,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('resume', response.json()['error'])
        create_job.assert_not_called()

    @patch('apps.authentication.middleware.users_collection.find_one')
    @patch('apps.jobs.views.get_job_resume', return_value=b'%PDF-1.7\nresume')
    def test_resume_view_is_authenticated_and_returns_inline_pdf(
        self, get_resume, find_user
    ):
        find_user.return_value = {'_id': self.user_id}

        response = self.client.get(
            f'/api/jobs/{self.job_id}/resume/',
            **self.authorization,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertEqual(response['Content-Disposition'], 'inline; filename="resume.pdf"')
        self.assertEqual(response['Cache-Control'], 'private, no-store')
        self.assertEqual(response.content, b'%PDF-1.7\nresume')
        get_resume.assert_called_once_with(self.job_id, self.user_id)


class JobResumeServiceTests(SimpleTestCase):
    @patch('apps.jobs.services.jobs_collection.find_one')
    def test_resume_lookup_is_scoped_to_job_owner(self, find_job):
        find_job.return_value = {'resume_pdf': b'%PDF-1.7'}
        job_id = '507f1f77bcf86cd799439012'
        user_id = ObjectId('507f1f77bcf86cd799439011')

        result = get_job_resume(job_id, user_id)

        self.assertEqual(result, b'%PDF-1.7')
        find_job.assert_called_once_with(
            {
                '_id': ObjectId(job_id),
                'user_id': str(user_id),
                'has_resume': True,
            },
            {'resume_pdf': 1},
        )

    def test_formatted_job_exposes_resume_presence_without_file_contents(self):
        job = {
            '_id': ObjectId('507f1f77bcf86cd799439012'),
            'title': 'Engineer',
            'company': 'Example Co',
            'status': 'applied',
            'column_id': 'column-id',
            'board_id': 'board-id',
            'order': 100,
            'resume_pdf': b'%PDF-1.7',
            'has_resume': True,
        }

        formatted = format_job(job)

        self.assertTrue(formatted['has_resume'])
        self.assertNotIn('resume_pdf', formatted)
