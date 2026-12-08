import unittest
from unittest.mock import call, patch

from bson import ObjectId

from apps.analytics.services import (
    get_dashboard_summary,
    get_recent_applications,
    get_status_distribution,
)


class DashboardServiceTests(unittest.TestCase):
    @patch(
        'apps.analytics.services.jobs_collection.count_documents',
        side_effect=[4, 2, 1, 1, 5, 3, 2, 0],
    )
    def test_summary_reads_current_counts_from_mongodb_each_request(
        self, count_documents
    ):
        user_id = ObjectId('507f1f77bcf86cd799439011')
        user_id_value = str(user_id)

        summary = get_dashboard_summary(user_id)
        updated_summary = get_dashboard_summary(user_id)

        self.assertEqual(summary, {
            'total_jobs': 4,
            'interviewing': 2,
            'offers': 1,
            'rejected': 1,
        })
        self.assertEqual(updated_summary, {
            'total_jobs': 5,
            'interviewing': 3,
            'offers': 2,
            'rejected': 0,
        })

        expected_queries = [
            call({'user_id': user_id_value}),
            call({'user_id': user_id_value, 'status': 'interviewing'}),
            call({'user_id': user_id_value, 'status': 'offer'}),
            call({'user_id': user_id_value, 'status': 'rejected'}),
        ]
        self.assertEqual(
            count_documents.call_args_list,
            expected_queries + expected_queries,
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
        self.assertEqual(
            find_jobs.call_args.args[1],
            {'_id': 1, 'title': 1, 'company': 1, 'status': 1},
        )
