from django.db import transaction
from django.db.models import F
from rest_framework import mixins, permissions, serializers, viewsets

from .models import Encargo, Linea, Producto
from .serializers import EncargoSerializer, LineaSerializer, ProductoSerializer


class LineaViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Linea.objects.all()
    serializer_class = LineaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class EsStaffOSoloLectura(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == 'DELETE':
            return request.user.is_authenticated
        return request.user.is_authenticated and request.user.is_staff


class ProductoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ProductoSerializer
    permission_classes = [EsStaffOSoloLectura]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        queryset = Producto.objects.all().select_related('linea')
        if not (
            self.request.user.is_authenticated
            and self.request.user.is_staff
        ):
            queryset = queryset.filter(disponible=True)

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


class EncargoViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = EncargoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Encargo.objects.filter(usuario=self.request.user)

    @transaction.atomic
    def perform_create(self, serializer):
        usuario = self.request.user
        producto = serializer.validated_data['producto']
        cantidad = serializer.validated_data['cantidad']
        stock_actualizado = Producto.objects.filter(
            pk=producto.pk,
            disponible=True,
            stock__gte=cantidad,
        ).update(stock=F('stock') - cantidad)

        if not stock_actualizado:
            raise serializers.ValidationError({
                'cantidad': 'No hay stock suficiente para este encargo.',
            })

        serializer.save(
            usuario=usuario,
            nombre_cliente=usuario.get_full_name() or usuario.username,
            correo_cliente=usuario.email,
        )
