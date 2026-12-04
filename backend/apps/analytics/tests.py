import unittest
from unittest.mock import call, patch

from bson import ObjectId

from apps.analytics.services import (
    get_dashboard_summary,
    get_recent_applications,
    get_status_distribution,
)
from apps.jobs.services import clear_dashboard_cache
from services.redis_service import dashboard_summary_cache_key


class DashboardServiceTests(unittest.TestCase):
    @patch('apps.analytics.services.redis_client.setex')
    @patch('apps.analytics.services.redis_client.get', return_value=None)
    @patch('apps.analytics.services.jobs_collection.count_documents', side_effect=[4, 2, 1, 1])
    def test_summary_queries_string_user_id_and_caches_shared_key(
        self, count_documents, get_cache, set_cache
    ):
        user_id = ObjectId('507f1f77bcf86cd799439011')
        user_id_value = str(user_id)

        summary = get_dashboard_summary(user_id)

        self.assertEqual(summary, {
            'total_jobs': 4,
            'interviewing': 2,
            'offers': 1,
            'rejected': 1,
        })
        self.assertEqual(
            count_documents.call_args_list,
            [
                call({'user_id': user_id_value}),
                call({'user_id': user_id_value, 'status': 'interviewing'}),
                call({'user_id': user_id_value, 'status': 'offer'}),
                call({'user_id': user_id_value, 'status': 'rejected'}),
            ],
        )
        set_cache.assert_called_once()
        self.assertEqual(
            set_cache.call_args.args[0],
            dashboard_summary_cache_key(user_id_value),
        )

    @patch('apps.analytics.services.jobs_collection.aggregate', return_value=[])
    @patch('apps.analytics.services.jobs_collection.find')
    def test_other_analytics_queries_filter_by_string_user_id(
        self, find_jobs, aggregate_jobs
    ):
        user_id = ObjectId('507f1f77bcf86cd799439011')
        user_id_value = str(user_id)
        find_jobs.return_value.sort.return_value.limit.return_value = []

        get_status_distribution(user_id)
        get_recent_applications(user_id)

        self.assertEqual(
            aggregate_jobs.call_args.args[0][0],
            {'$match': {'user_id': user_id_value}},
        )
        self.assertEqual(find_jobs.call_args.args[0], {'user_id': user_id_value})

    @patch('apps.jobs.services.redis_client.delete')
    def test_job_updates_invalidate_dashboard_summary_cache(self, delete_cache):
        user_id = ObjectId('507f1f77bcf86cd799439011')

        clear_dashboard_cache(user_id)

        delete_cache.assert_called_once_with(dashboard_summary_cache_key(user_id))
