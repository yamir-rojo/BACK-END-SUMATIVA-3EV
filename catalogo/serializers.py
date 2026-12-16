from django.utils import timezone
from rest_framework import serializers

from .models import Encargo, Linea, Producto


class LineaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Linea
        fields = ('id', 'nombre')


class ProductoSerializer(serializers.ModelSerializer):
    linea = serializers.CharField(source='linea.nombre', read_only=True)
    linea_id = serializers.IntegerField(source='linea.id', read_only=True)
    agotado = serializers.SerializerMethodField()
    fotografia = serializers.ImageField(read_only=True)

    class Meta:
        model = Producto
        fields = (
            'id',
            'nombre',
            'linea',
            'linea_id',
            'precio',
            'porciones',
            'apto_celiacos',
            'stock',
            'agotado',
            'disponible',
            'fotografia',
        )
        read_only_fields = (
            'id',
            'nombre',
            'linea',
            'linea_id',
            'porciones',
            'apto_celiacos',
            'agotado',
            'fotografia',
        )

    def get_agotado(self, obj):
        return obj.stock == 0


class EncargoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(
        source='producto.nombre',
        read_only=True,
    )
    cantidad = serializers.IntegerField(min_value=1, max_value=3)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = Encargo
        fields = (
            'id',
            'codigo',
            'producto',
            'producto_nombre',
            'fecha_retiro',
            'cantidad',
            'total',
            'fecha_hora',
        )
        read_only_fields = (
            'id',
            'codigo',
            'producto_nombre',
            'total',
            'fecha_hora',
        )

    def validate_fecha_retiro(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                'La fecha de retiro no puede ser anterior a hoy.',
            )
        return value

    def validate(self, attrs):
        producto = attrs['producto']
        cantidad = attrs['cantidad']

        if not producto.disponible:
            raise serializers.ValidationError({
                'producto': 'El producto no está disponible.',
            })
        if producto.stock <= 0:
            raise serializers.ValidationError({
                'producto': 'El producto no tiene stock disponible.',
            })
        if cantidad > producto.stock:
            raise serializers.ValidationError({
                'cantidad': f'Solo hay {producto.stock} unidades disponibles.',
            })

        return attrs
