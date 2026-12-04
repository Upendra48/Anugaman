from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.decorators import api_view


def home(request):
    return render(request, 'core/home.html')


def register_page(request):
    return render(request, 'core/register.html')


@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy'})