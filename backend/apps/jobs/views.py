from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response
from rest_framework import status

from apps.authentication.middleware import jwt_required

from services.validators import validate_job_data

from .services import(
    create_job,
    get_job,
    get_jobs,
    update_job,
    delete_job,
    move_job
)


def _create_job_response(request):
    errors = validate_job_data(request.data)
    if errors:
        return Response(
            {'success': False, 'error': errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    result = create_job(request.data, request.user['_id'])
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


def _update_job_response(request, job_id):
    job = update_job(job_id, request.data, request.user['_id'])
    if not job:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(job, status=status.HTTP_200_OK)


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