from rest_framework import serializers

from .models import Linea, Producto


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
