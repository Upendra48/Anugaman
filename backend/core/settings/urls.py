"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from core.views import health_check, home, register_page
from apps.authentication.views import test_db

# Swagger/OpenAPI schema view
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="Job Tracker API",
        default_version='1.0.0',
        description="API documentation for the Job Tracker application",
    ),
    public=True,
    permission_classes=[permissions.AllowAny]
)
swagger_ui_view = schema_view.with_ui('swagger', cache_timeout=0)

urlpatterns = [
    path('', home, name='home'),
    path('register/', register_page, name='register-page'),
    path('admin/', admin.site.urls),

    # Unversioned API endpoints
    path('api/', include('apps.authentication.urls')),
    path('api/boards/', include('apps.boards.urls')),
    path('api/jobs/', include('apps.jobs.urls')),
    path('api/analytics/', include('apps.analytics.urls')),

    # API endpoint for testing database connection
    path('test-db/', test_db),

    # Swagger/OpenAPI schema endpoints
    path('api/docs/', lambda request: redirect('/'), name='api-docs-root'),
    path('api/docs/swagger/', swagger_ui_view, name='schema-swagger-ui'),
    path('api/docs/redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),

    # health check endpoint
    path('health/', health_check, name='health-check'),
]
