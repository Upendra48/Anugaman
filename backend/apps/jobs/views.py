from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse

from apps.authentication.middleware import jwt_required

from services.validators import validate_job_data, validate_resume_pdf

from .services import(
    create_job,
    get_job,
    get_jobs,
    update_job,
    delete_job,
    move_job,
    get_job_resume,
)


def _create_job_response(request):
    errors = validate_job_data(request.data)
    resume_file = request.FILES.get('resume')
    resume_error = validate_resume_pdf(resume_file)
    if resume_error:
        errors['resume'] = resume_error

    if errors:
        return Response(
            {'success': False, 'error': errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    resume_pdf = resume_file.read() if resume_file else None
    result = create_job(request.data, request.user['_id'], resume_pdf)
    if isinstance(result, tuple):
        return Response(
            {'error': result[1]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(result, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@authentication_classes([])
@jwt_required
def job_detail_view(request, job_id):
    if request.method == 'GET':
        return _get_job_response(request, job_id)
    if request.method in ('PUT', 'PATCH'):
        return _update_job_response(request, job_id)
    return _delete_job_response(request, job_id)


def _get_job_response(request, job_id):
    job = get_job(job_id, request.user['_id'])
    if not job:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(job, status=status.HTTP_200_OK)


@api_view(['GET'])
@authentication_classes([])
@jwt_required
def job_resume_view(request, job_id):
    resume_pdf = get_job_resume(job_id, request.user['_id'])
    if resume_pdf is None:
        return Response({'error': 'Resume not found'}, status=status.HTTP_404_NOT_FOUND)

    response = HttpResponse(bytes(resume_pdf), content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="resume.pdf"'
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


def _update_job_response(request, job_id):
    resume_file = request.FILES.get('resume')
    resume_error = validate_resume_pdf(resume_file)
    if resume_error:
        return Response(
            {'success': False, 'error': {'resume': resume_error}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    resume_pdf = resume_file.read() if resume_file else None
    remove_resume = request.data.get('remove_resume') in ('true', '1', 'on')
    result = update_job(
        job_id,
        request.data,
        request.user['_id'],
        resume_pdf=resume_pdf,
        remove_resume=remove_resume,
    )
    if isinstance(result, tuple) or not result:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(result, status=status.HTTP_200_OK)


def _delete_job_response(request, job_id):
    deleted, message = delete_job(job_id, request.user['_id'])
    if not deleted:
        return Response({'error': message}, status=status.HTTP_404_NOT_FOUND)
    return Response({'message': message}, status=status.HTTP_200_OK)


@api_view(['GET', 'POST'])
@authentication_classes([])
@jwt_required
def get_jobs_view(request):
    if request.method == 'POST':
        return _create_job_response(request)

    page = int(
        request.query_params.get('page', 1)
    )
    
    limit = int(
        request.query_params.get('limit', 10)
    )
    
    search = request.query_params.get('search')
    
    status_filter = request.GET.get('status')
    
    data = get_jobs(
        request.user['_id'],
        page,
        limit,
        search,
        status_filter
    )
    
    return Response(data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
@authentication_classes([])
@jwt_required
def move_job_view(request, job_id):
    
    target_column_id = request.data.get('target_column_id')
    
    
    new_order = request.data.get('new_order')
    
    moved_job = move_job(
        job_id,
        target_column_id,
        new_order,
        request.user['_id']
    )
    
    if not moved_job:
        return Response({'error': 'Move failed'}, status=status.HTTP_400_BAD_REQUEST)
    
    return Response(moved_job, status=status.HTTP_200_OK)