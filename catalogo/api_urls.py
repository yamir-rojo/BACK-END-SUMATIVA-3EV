from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .api_views import LineaViewSet, ProductoViewSet

router = DefaultRouter()
router.register('lineas', LineaViewSet, basename='api-lineas')
router.register('productos', ProductoViewSet, basename='api-productos')

urlpatterns = [
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    *router.urls,
]
