"""
URL configuration for bikesharing_api project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions, schemas

schema_view = get_schema_view (
    openapi.Info(
        title='Bike Sharing API',
        default_version='v1',
        description="This is the DJANGO Framework for our Bike Sharing",
        terms_of_service="https://example.com",
        contact=openapi.Contact(email='contactexample@example.com'),
        license=openapi.License(name='BSD License')
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('admin-uC45f5/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')), #session based auth for browsable API
    path('swagger.<format>/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),

    path('schema/', schemas.get_schema_view(title='Bike Sharing API')),

    path('api/v1/bikes/', include('bikes.urls')),
    path('api/v1/auth/', include('dj_rest_auth.urls')), #token based auth for the REST API (frontends)
    path('api/v1/auth/registration/', include('dj_rest_auth.registration.urls')), #to create new accounts
]
