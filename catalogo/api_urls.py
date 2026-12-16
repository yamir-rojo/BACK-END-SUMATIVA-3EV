from rest_framework.routers import DefaultRouter

from .api_views import LineaViewSet, ProductoViewSet

router = DefaultRouter()
router.register('lineas', LineaViewSet, basename='api-lineas')
router.register('productos', ProductoViewSet, basename='api-productos')

urlpatterns = router.urls
