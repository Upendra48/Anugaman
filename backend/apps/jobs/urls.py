from django.urls import path, re_path

from .views import(
    get_jobs_view,
    job_detail_view,
    move_job_view,
    job_resume_view,
)

urlpatterns = [
    path('', get_jobs_view, name='get_jobs'),
    re_path(
        r'^(?P<job_id>[0-9a-fA-F]{24})/resume/$',
        job_resume_view,
        name='get_job_resume',
    ),
    re_path(r'^(?P<job_id>[0-9a-fA-F]{24})/$', job_detail_view, name='get_job'),
    re_path(
        r'^(?P<job_id>[0-9a-fA-F]{24})/move/$',
        move_job_view,
        name='move_job',
    ),
]