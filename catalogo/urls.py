from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'catalogo'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('registro/', views.registro, name='registro'),
    path(
        'entrar/',
        auth_views.LoginView.as_view(
            template_name='catalogo/login.html',
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('salir/', auth_views.LogoutView.as_view(), name='logout'),
    path('mis-encargos/', views.mis_encargos, name='mis_encargos'),
    path('productos/<int:pk>/', views.detalle_producto, name='detalle_producto'),
    path(
        'encargos/<uuid:codigo>/comprobante/',
        views.comprobante_encargo,
        name='comprobante_encargo',
    ),
]
