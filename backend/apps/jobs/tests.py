from unittest.mock import patch

from bson import ObjectId
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart

from apps.authentication.jwt_utils import generate_access_token
from apps.jobs.services import (
    format_job,
    get_job_resume,
    update_job as update_job_service,
)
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
    @patch('apps.jobs.views.update_job')
    def test_update_job_accepts_a_replacement_resume(
        self, update_job, find_user
    ):
        find_user.return_value = {'_id': self.user_id}
        update_job.return_value = {'_id': self.job_id, 'has_resume': True}
        pdf_content = b'%PDF-1.7\nreplacement'
        uploaded_file = SimpleUploadedFile(
            'updated-resume.pdf',
            pdf_content,
            content_type='application/pdf',
        )

        response = self.client.patch(
            f'/api/jobs/{self.job_id}/',
            encode_multipart(
                BOUNDARY,
                {'title': 'Updated engineer', 'resume': uploaded_file},
            ),
            content_type=MULTIPART_CONTENT,
            **self.authorization,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(update_job.call_args.kwargs['resume_pdf'], pdf_content)
        self.assertFalse(update_job.call_args.kwargs['remove_resume'])

    @patch('apps.authentication.middleware.users_collection.find_one')
    @patch('apps.jobs.views.update_job')
    def test_update_job_rejects_invalid_resume_before_storage(
        self, update_job, find_user
    ):
        find_user.return_value = {'_id': self.user_id}
        uploaded_file = SimpleUploadedFile('resume.pdf', b'not a PDF')

        response = self.client.patch(
            f'/api/jobs/{self.job_id}/',
            encode_multipart(
                BOUNDARY,
                {'title': 'Updated engineer', 'resume': uploaded_file},
            ),
            content_type=MULTIPART_CONTENT,
            **self.authorization,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('resume', response.json()['error'])
        update_job.assert_not_called()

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
    job_id = '507f1f77bcf86cd799439012'
    user_id = ObjectId('507f1f77bcf86cd799439011')

    def make_job(self, has_resume=False):
        return {
            '_id': ObjectId(self.job_id),
            'title': 'Engineer',
            'company': 'Example Co',
            'status': 'applied',
            'column_id': 'column-id',
            'board_id': 'board-id',
            'order': 100,
            'has_resume': has_resume,
        }

    @patch('apps.jobs.services.jobs_collection.update_one')
    @patch('apps.jobs.services.jobs_collection.find_one')
    def test_update_job_replaces_resume_without_changing_job_scope(
        self, find_job, update_job
    ):
        find_job.side_effect = [
            self.make_job(has_resume=False),
            self.make_job(has_resume=True),
        ]
        pdf_content = b'%PDF-1.7\nreplacement'

        result = update_job_service(
            self.job_id,
            {'title': 'Engineer'},
            self.user_id,
            resume_pdf=pdf_content,
        )

        self.assertTrue(result['has_resume'])
        filter_query = {
            '_id': ObjectId(self.job_id),
            'user_id': str(self.user_id),
        }
        update_job.assert_called_once_with(
            filter_query,
            {
                '$set': {
                    'title': 'Engineer',
                    'company': 'Example Co',
                    'location': None,
                    'salary': None,
                    'description': None,
                    'has_resume': True,
                    'resume_pdf': pdf_content,
                }
            },
        )

    @patch('apps.jobs.services.jobs_collection.update_one')
    @patch('apps.jobs.services.jobs_collection.find_one')
    def test_update_job_removes_resume_only_when_requested(
        self, find_job, update_job
    ):
        find_job.side_effect = [
            self.make_job(has_resume=True),
            self.make_job(has_resume=False),
        ]

        result = update_job_service(
            self.job_id,
            {'title': 'Engineer'},
            self.user_id,
            remove_resume=True,
        )

        self.assertFalse(result['has_resume'])
        self.assertEqual(
            update_job.call_args.args[1]['$unset'],
            {'resume_pdf': ''},
        )
        self.assertFalse(
            update_job.call_args.args[1]['$set']['has_resume']
        )

    @patch('apps.jobs.services.jobs_collection.update_one')
    @patch('apps.jobs.services.jobs_collection.find_one')
    def test_update_job_keeps_resume_when_no_resume_change_is_requested(
        self, find_job, update_job
    ):
        find_job.side_effect = [
            self.make_job(has_resume=True),
            self.make_job(has_resume=True),
        ]

        result = update_job_service(
            self.job_id,
            {'title': 'Updated engineer'},
            self.user_id,
        )

        self.assertTrue(result['has_resume'])
        update_data = update_job.call_args.args[1]['$set']
        self.assertNotIn('has_resume', update_data)
        self.assertNotIn('resume_pdf', update_data)
        self.assertNotIn('$unset', update_job.call_args.args[1])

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
