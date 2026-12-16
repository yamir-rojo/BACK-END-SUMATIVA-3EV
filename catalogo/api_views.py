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
        queryset = Producto.objects.filter(disponible=True).select_related('linea')
        linea_id = self.request.query_params.get('linea', '').strip()
        buscar = self.request.query_params.get('buscar', '').strip()

        if linea_id:
            if linea_id.isdecimal():
                queryset = queryset.filter(linea_id=int(linea_id))
            else:
                queryset = queryset.none()

        if buscar:
            queryset = queryset.filter(nombre__icontains=buscar)

        return queryset
