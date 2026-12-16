from django.urls import path

from . import views

app_name = 'catalogo'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('registro/', views.registro, name='registro'),
    path('productos/<int:pk>/', views.detalle_producto, name='detalle_producto'),
    path(
        'encargos/<uuid:codigo>/comprobante/',
        views.comprobante_encargo,
        name='comprobante_encargo',
    ),
]
