from rest_framework import mixins, permissions, viewsets

from .models import Linea, Producto
from .serializers import LineaSerializer, ProductoSerializer


class LineaViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Linea.objects.all()
    serializer_class = LineaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class ProductoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ProductoSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        return Producto.objects.filter(disponible=True).select_related('linea')
