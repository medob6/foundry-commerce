from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from .health import health

urlpatterns = [
    path('healthz/', health, name='health'),
    path('', TemplateView.as_view(template_name='product/storefront.html'), name='storefront'),
    path('admin/', admin.site.urls),
    path('api/', include('product.urls')),
    path('api/schema/', SpectacularAPIView.as_view(permission_classes=[AllowAny]), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[AllowAny]), name='swagger-ui'),
]
