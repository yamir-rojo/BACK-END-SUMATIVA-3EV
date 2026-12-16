from datetime import timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from .admin import EncargoAdmin, ProductoAdmin
from .models import Encargo, Linea, Producto


class CatalogoModelsTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username='ana',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='Pasteleria.2026!',
        )
        self.linea = Linea.objects.create(nombre='Tortas')
        self.producto = Producto.objects.create(
            nombre='Torta de chocolate',
            linea=self.linea,
            fotografia='productos/torta.jpg',
            precio=18000,
            porciones=10,
            apto_celiacos=False,
            stock=3,
            disponible=True,
        )

    def test_linea_nombre_es_unico(self):
        self.assertEqual(str(self.linea), 'Tortas')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Linea.objects.create(nombre='Tortas')

    def test_encargo_genera_codigo_y_se_elimina_con_producto(self):
        encargo = Encargo.objects.create(
            usuario=self.usuario,
            producto=self.producto,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            fecha_retiro='2026-11-20',
            cantidad=1,
        )

        self.assertIsNotNone(encargo.codigo)
        self.assertIn('Torta de chocolate', str(encargo))
        self.producto.delete()

        self.assertFalse(Encargo.objects.filter(pk=encargo.pk).exists())

    def test_productos_y_encargos_se_eliminan_con_linea(self):
        encargo = Encargo.objects.create(
            usuario=self.usuario,
            producto=self.producto,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            fecha_retiro='2026-11-20',
            cantidad=1,
        )

        self.linea.delete()

        self.assertFalse(Producto.objects.filter(pk=self.producto.pk).exists())
        self.assertFalse(Encargo.objects.filter(pk=encargo.pk).exists())


class CatalogoAdminTests(TestCase):
    def test_producto_muestra_precio_en_pesos_chilenos_y_permite_filtrar(self):
        linea = Linea.objects.create(nombre='Tortas')
        producto = Producto(
            nombre='Torta de chocolate',
            linea=linea,
            precio=18990,
            porciones=10,
        )
        admin_producto = ProductoAdmin(Producto, admin.site)

        self.assertEqual(admin_producto.precio_en_pesos(producto), '$18.990')
        self.assertEqual(admin_producto.list_filter[0][0], 'linea')
        self.assertIn('apto_celiacos', admin_producto.list_filter)
        self.assertIn('nombre', admin_producto.search_fields)

    def test_encargos_se_filtran_por_producto_y_fecha_de_retiro(self):
        admin_encargo = EncargoAdmin(Encargo, admin.site)

        self.assertIn('usuario', admin_encargo.list_display)
        self.assertEqual(admin_encargo.list_filter[0][0], 'producto')
        self.assertIn('fecha_retiro', admin_encargo.list_filter)
        self.assertIn('usuario__username', admin_encargo.search_fields)
        self.assertIn('nombre_cliente', admin_encargo.search_fields)
        self.assertIn('correo_cliente', admin_encargo.search_fields)

    def test_filtro_por_producto_se_muestra_con_un_solo_producto(self):
        linea = Linea.objects.create(nombre='Tortas')
        Producto.objects.create(
            nombre='Torta de chocolate',
            linea=linea,
            fotografia='productos/torta.jpg',
            precio=18000,
            porciones=10,
        )
        superusuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(superusuario)
        response = self.client.get(reverse('admin:catalogo_encargo_changelist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Por producto')

    def test_filtro_por_linea_se_muestra_con_una_sola_linea(self):
        linea = Linea.objects.create(nombre='Tortas')
        Producto.objects.create(
            nombre='Torta de chocolate',
            linea=linea,
            fotografia='productos/torta.jpg',
            precio=18000,
            porciones=10,
        )
        superusuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(superusuario)
        response = self.client.get(reverse('admin:catalogo_producto_changelist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Por linea')

    def test_grupo_cocina_tiene_permisos_solicitados(self):
        grupo = Group.objects.get(name='Cocina')
        permisos = set(grupo.permissions.values_list('codename', flat=True))

        self.assertEqual(
            permisos,
            {
                'view_linea',
                'add_linea',
                'change_linea',
                'view_producto',
                'add_producto',
                'change_producto',
                'view_encargo',
            },
        )


class CatalogoPublicoTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username='ana_cliente',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='Pasteleria.2026!',
        )
        self.linea = Linea.objects.create(nombre='Tortas')
        self.otra_linea = Linea.objects.create(nombre='Galletas')
        self.producto = Producto.objects.create(
            nombre='Torta de chocolate',
            linea=self.linea,
            fotografia='productos/chocolate.jpg',
            precio=18990,
            porciones=10,
            apto_celiacos=True,
            stock=4,
            disponible=True,
        )
        self.producto_no_disponible = Producto.objects.create(
            nombre='Torta agotada',
            linea=self.linea,
            fotografia='productos/agotada.jpg',
            precio=12000,
            porciones=8,
            stock=0,
            disponible=False,
        )
        self.producto_agotado = Producto.objects.create(
            nombre='Torta sin stock',
            linea=self.linea,
            fotografia='productos/sin-stock.jpg',
            precio=16000,
            porciones=8,
            stock=0,
            disponible=True,
        )

    def test_inicio_muestra_productos_disponibles_y_precio_en_pesos(self):
        response = self.client.get(reverse('catalogo:inicio'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Torta de chocolate')
        self.assertContains(response, 'Tortas')
        self.assertContains(response, '$18.990')
        self.assertContains(response, '/media/productos/chocolate.jpg')
        self.assertContains(response, 'Torta sin stock')
        self.assertContains(response, 'Agotado por hoy')
        self.assertNotContains(response, 'Torta agotada')

    def test_busqueda_y_linea_se_pueden_aplicar_juntas(self):
        producto_misma_linea = Producto.objects.create(
            nombre='Torta de frutilla',
            linea=self.linea,
            fotografia='productos/frutilla.jpg',
            precio=15000,
            porciones=8,
        )
        Producto.objects.create(
            nombre='Galletas de frutilla',
            linea=self.otra_linea,
            fotografia='productos/galletas.jpg',
            precio=5000,
            porciones=2,
        )

        response = self.client.get(
            reverse('catalogo:inicio'),
            {'q': 'FRUTILLA', 'linea': self.linea.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['productos']),
            [producto_misma_linea],
        )

    def test_detalle_muestra_todos_los_datos_y_usa_plantilla_base(self):
        response = self.client.get(
            reverse('catalogo:detalle_producto', args=[self.producto.pk]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Administración')
        self.assertContains(response, '/media/productos/chocolate.jpg')
        self.assertContains(response, 'Torta de chocolate')
        self.assertContains(response, 'Tortas')
        self.assertContains(response, '$18.990')
        self.assertContains(response, '<dd>10</dd>', html=True)
        self.assertContains(response, 'Apto para celíacos')
        self.assertContains(response, '<dd>Sí</dd>', html=True)
        self.assertContains(response, 'Stock del día')
        self.assertContains(response, '<dd>4</dd>', html=True)
        self.assertContains(response, 'Disponible para la venta')

    def test_producto_sin_stock_se_muestra_agotado_y_no_acepta_encargos(self):
        self.client.force_login(self.usuario)
        url = reverse('catalogo:detalle_producto', args=[self.producto_agotado.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Agotado por hoy')
        self.assertNotContains(response, 'Confirmar encargo')

        response = self.client.post(
            url,
            {
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Agotado por hoy')
        self.assertFalse(Encargo.objects.exists())

    def test_detalle_responde_404_para_producto_inexistente_o_no_disponible(self):
        with override_settings(DEBUG=False):
            for pk in (self.producto_no_disponible.pk, self.producto.pk + 100):
                with self.subTest(pk=pk):
                    response = self.client.get(
                        reverse('catalogo:detalle_producto', args=[pk]),
                    )
                    self.assertEqual(response.status_code, 404)
                    self.assertContains(response, 'Administración', status_code=404)

    def test_visitante_sin_sesion_es_llevado_a_login_y_vuelve_al_producto(self):
        url_detalle = reverse('catalogo:detalle_producto', args=[self.producto.pk])
        resp_get = self.client.get(url_detalle)
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, f"{reverse('catalogo:login')}?next={url_detalle}")

        resp_post = self.client.post(
            url_detalle,
            {
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 1,
            },
        )
        self.assertRedirects(
            resp_post,
            f"{reverse('catalogo:login')}?next={url_detalle}",
        )
        self.assertFalse(Encargo.objects.exists())

        resp_login = self.client.post(
            reverse('catalogo:login'),
            {
                'username': 'ana_cliente',
                'password': 'Pasteleria.2026!',
                'next': url_detalle,
            },
        )
        self.assertRedirects(resp_login, url_detalle)

    def test_usuario_con_sesion_encarga_y_asocia_datos_de_la_cuenta(self):
        self.client.force_login(self.usuario)
        response = self.client.post(
            reverse('catalogo:detalle_producto', args=[self.producto.pk]),
            {
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 2,
            },
            follow=True,
        )

        encargo = Encargo.objects.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(encargo.usuario, self.usuario)
        self.assertEqual(encargo.producto, self.producto)
        self.assertEqual(encargo.nombre_cliente, 'Ana Pérez')
        self.assertEqual(encargo.correo_cliente, 'ana@example.com')
        self.assertEqual(encargo.fecha_retiro, timezone.localdate())
        self.assertEqual(encargo.cantidad, 2)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)
        self.assertContains(response, 'Comprobante de encargo')
        self.assertContains(response, str(encargo.codigo))
        self.assertContains(response, 'Torta de chocolate')
        self.assertContains(response, 'Ana Pérez')
        self.assertContains(response, '<dd>2</dd>', html=True)
        self.assertContains(
            response,
            encargo.fecha_retiro.strftime('%d/%m/%Y'),
        )
        self.assertContains(response, '$37.980')
        self.assertContains(
            response,
            timezone.localtime(encargo.fecha_hora).strftime('%d/%m/%Y %H:%M'),
        )
        self.assertEqual(response.context['total'], 37980)

    def test_recargar_comprobante_no_duplica_encargo_ni_descuenta_stock(self):
        self.client.force_login(self.usuario)
        response = self.client.post(
            reverse('catalogo:detalle_producto', args=[self.producto.pk]),
            {
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 2,
            },
        )

        self.assertEqual(response.status_code, 302)
        url_comprobante = response['Location']
        self.assertEqual(Encargo.objects.count(), 1)

        for _ in range(2):
            response = self.client.get(url_comprobante)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Comprobante de encargo')
            self.assertEqual(Encargo.objects.count(), 1)
            self.producto.refresh_from_db()
            self.assertEqual(self.producto.stock, 2)

    def test_encargo_rechaza_datos_fuera_de_limites_o_invalidos(self):
        self.client.force_login(self.usuario)
        casos_invalidos = (
            ({'cantidad': 0}, 'cantidad'),
            ({'cantidad': 4}, 'cantidad'),
            (
                {
                    'fecha_retiro': (
                        timezone.localdate() - timedelta(days=1)
                    ).isoformat(),
                },
                'fecha_retiro',
            ),
        )
        url = reverse('catalogo:detalle_producto', args=[self.producto.pk])

        for datos_invalidos, campo in casos_invalidos:
            with self.subTest(campo=campo, datos=datos_invalidos):
                datos = {
                    'fecha_retiro': timezone.localdate().isoformat(),
                    'cantidad': 2,
                }
                datos.update(datos_invalidos)

                response = self.client.post(url, datos)

                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['formulario'].has_error(campo))
                self.assertFalse(Encargo.objects.exists())

    def test_encargo_rechaza_cantidad_superior_al_stock_e_indica_disponibilidad(self):
        self.client.force_login(self.usuario)
        Producto.objects.filter(pk=self.producto.pk).update(stock=2)
        response = self.client.post(
            reverse('catalogo:detalle_producto', args=[self.producto.pk]),
            {
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 3,
            },
        )

        formulario = response.context['formulario']
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            formulario.errors['cantidad'],
            ['Solo hay 2 unidades disponibles.'],
        )
        self.assertFalse(Encargo.objects.exists())
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    def test_mis_encargos_exige_sesion_y_lista_solo_propios_del_mas_reciente_al_mas_antiguo(self):
        url_mis_encargos = reverse('catalogo:mis_encargos')
        resp_anonimo = self.client.get(url_mis_encargos)
        self.assertRedirects(
            resp_anonimo,
            f"{reverse('catalogo:login')}?next={url_mis_encargos}",
        )

        otro_usuario = get_user_model().objects.create_user(
            username='otro_cliente',
            first_name='Pedro Soto',
            email='pedro@example.com',
            password='Pasteleria.2026!',
        )
        otro_producto = Producto.objects.create(
            nombre='Galletas de mantequilla',
            linea=self.otra_linea,
            fotografia='productos/galletas.jpg',
            precio=4500,
            porciones=6,
            stock=5,
            disponible=True,
        )
        encargo_antiguo = Encargo.objects.create(
            usuario=self.usuario,
            producto=self.producto,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        encargo_reciente = Encargo.objects.create(
            usuario=self.usuario,
            producto=otro_producto,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            fecha_retiro=timezone.localdate() + timedelta(days=1),
            cantidad=3,
        )
        encargo_ajeno = Encargo.objects.create(
            usuario=otro_usuario,
            producto=self.producto,
            nombre_cliente='Pedro Soto',
            correo_cliente='pedro@example.com',
            fecha_retiro=timezone.localdate(),
            cantidad=2,
        )

        self.client.force_login(self.usuario)
        response = self.client.get(url_mis_encargos)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['encargos']),
            [encargo_reciente, encargo_antiguo],
        )
        self.assertContains(response, str(encargo_reciente.codigo))
        self.assertContains(response, 'Galletas de mantequilla')
        self.assertContains(response, '$13.500')
        self.assertContains(response, str(encargo_antiguo.codigo))
        self.assertContains(response, '$18.990')
        self.assertNotContains(response, str(encargo_ajeno.codigo))

    def test_comprobante_solo_es_visible_para_su_dueno_y_responde_404_a_otra_cuenta(self):
        encargo_propio = Encargo.objects.create(
            usuario=self.usuario,
            producto=self.producto,
            nombre_cliente='Ana Pérez',
            correo_cliente='ana@example.com',
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        otro_usuario = get_user_model().objects.create_user(
            username='intruso',
            first_name='Intruso',
            email='intruso@example.com',
            password='Pasteleria.2026!',
        )
        url_comprobante = reverse(
            'catalogo:comprobante_encargo',
            args=[encargo_propio.codigo],
        )

        resp_sin_sesion = self.client.get(url_comprobante)
        self.assertRedirects(
            resp_sin_sesion,
            f"{reverse('catalogo:login')}?next={url_comprobante}",
        )

        self.client.force_login(otro_usuario)
        with override_settings(DEBUG=False):
            resp_ajeno = self.client.get(url_comprobante)
        self.assertEqual(resp_ajeno.status_code, 404)

        self.client.force_login(self.usuario)
        resp_dueno = self.client.get(url_comprobante)
        self.assertEqual(resp_dueno.status_code, 200)
        self.assertContains(resp_dueno, str(encargo_propio.codigo))


class CuentasUsuarioTests(TestCase):
    def test_registro_crea_cuenta_con_nombre_correo_y_valida_contrasena(self):
        response = self.client.post(
            reverse('catalogo:registro'),
            {
                'username': 'cliente_nuevo',
                'first_name': 'Camila Soto',
                'email': 'Camila@Example.com',
                'password1': 'Pasteleria.2026!',
                'password2': 'Pasteleria.2026!',
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        usuario = get_user_model().objects.get(username='cliente_nuevo')
        self.assertEqual(usuario.first_name, 'Camila Soto')
        self.assertEqual(usuario.email, 'camila@example.com')
        self.assertTrue(usuario.check_password('Pasteleria.2026!'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_registro_rechaza_correo_repetido_o_vacio_y_contrasena_debil(self):
        get_user_model().objects.create_user(
            username='existente',
            first_name='Pedro',
            email='repetido@example.com',
            password='Pasteleria.2026!',
        )

        resp_duplicado = self.client.post(
            reverse('catalogo:registro'),
            {
                'username': 'otro_usuario',
                'first_name': 'Otro',
                'email': 'REPETIDO@example.com',
                'password1': 'Pasteleria.2026!',
                'password2': 'Pasteleria.2026!',
            },
        )
        self.assertEqual(resp_duplicado.status_code, 200)
        self.assertTrue(resp_duplicado.context['formulario'].has_error('email'))

        resp_sin_correo = self.client.post(
            reverse('catalogo:registro'),
            {
                'username': 'sin_correo',
                'first_name': 'Otro',
                'email': '',
                'password1': 'Pasteleria.2026!',
                'password2': 'Pasteleria.2026!',
            },
        )
        self.assertTrue(resp_sin_correo.context['formulario'].has_error('email'))

        resp_clave_debil = self.client.post(
            reverse('catalogo:registro'),
            {
                'username': 'clave_numerica',
                'first_name': 'Otro',
                'email': 'unico@example.com',
                'password1': '12345678',
                'password2': '12345678',
            },
        )
        self.assertTrue(resp_clave_debil.context['formulario'].has_error('password2'))

    def test_inicio_cierre_de_sesion_y_menu_segun_sesion(self):
        get_user_model().objects.create_user(
            username='maria_p',
            first_name='María Pérez',
            email='maria@example.com',
            password='Pasteleria.2026!',
        )

        portada_sin_sesion = self.client.get(reverse('catalogo:inicio'))
        self.assertContains(portada_sin_sesion, 'Entrar')
        self.assertContains(portada_sin_sesion, 'Registrarse')
        self.assertNotContains(portada_sin_sesion, 'Salir')

        resp_login = self.client.post(
            reverse('catalogo:login'),
            {'username': 'maria_p', 'password': 'Pasteleria.2026!'},
            follow=True,
        )
        self.assertEqual(resp_login.status_code, 200)
        self.assertTrue(resp_login.wsgi_request.user.is_authenticated)
        self.assertContains(resp_login, 'María Pérez')
        self.assertContains(resp_login, 'Salir')

        resp_logout = self.client.post(reverse('catalogo:logout'), follow=True)
        self.assertEqual(resp_logout.status_code, 200)
        self.assertFalse(resp_logout.wsgi_request.user.is_authenticated)
        self.assertContains(resp_logout, 'Entrar')
        self.assertContains(resp_logout, 'Registrarse')


class ApiPublicaCatalogoTests(TestCase):
    def setUp(self):
        self.linea_tortas = Linea.objects.create(nombre='Tortas')
        self.linea_galletas = Linea.objects.create(nombre='Galletas')
        self.producto_disponible = Producto.objects.create(
            nombre='Torta de chocolate',
            linea=self.linea_tortas,
            fotografia='productos/chocolate.jpg',
            precio=18990,
            porciones=10,
            apto_celiacos=True,
            stock=4,
            disponible=True,
        )
        self.producto_agotado = Producto.objects.create(
            nombre='Galletas de avena',
            linea=self.linea_galletas,
            fotografia='productos/galletas.jpg',
            precio=4500,
            porciones=6,
            apto_celiacos=False,
            stock=0,
            disponible=True,
        )
        self.producto_oculto = Producto.objects.create(
            nombre='Torta reservada',
            linea=self.linea_tortas,
            fotografia='productos/queque.jpg',
            precio=15000,
            porciones=8,
            stock=2,
            disponible=False,
        )

    def test_api_lineas_devuelve_listado_en_json_sin_token(self):
        response = self.client.get('/api/lineas/')
        self.assertEqual(response.status_code, 200)
        datos = response.json()
        nombres = [item['nombre'] for item in datos]
        self.assertEqual(nombres, ['Galletas', 'Tortas'])

    def test_api_productos_devuelve_solo_disponibles_con_linea_agotado_y_url_completa(self):
        response = self.client.get('/api/productos/')
        self.assertEqual(response.status_code, 200)
        datos = response.json()
        self.assertEqual(len(datos), 2)

        por_nombre = {item['nombre']: item for item in datos}
        self.assertNotIn('Torta reservada', por_nombre)

        torta = por_nombre['Torta de chocolate']
        self.assertEqual(torta['linea'], 'Tortas')
        self.assertEqual(torta['precio'], 18990)
        self.assertEqual(torta['stock'], 4)
        self.assertFalse(torta['agotado'])
        self.assertEqual(
            torta['fotografia'],
            'http://testserver/media/productos/chocolate.jpg',
        )

        galletas = por_nombre['Galletas de avena']
        self.assertTrue(galletas['agotado'])

    def test_api_detalle_producto_disponible_y_404_en_no_disponible_o_inexistente(self):
        resp_ok = self.client.get(f'/api/productos/{self.producto_disponible.pk}/')
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(resp_ok.json()['nombre'], 'Torta de chocolate')

        resp_no_disp = self.client.get(f'/api/productos/{self.producto_oculto.pk}/')
        self.assertEqual(resp_no_disp.status_code, 404)

        resp_inexistente = self.client.get('/api/productos/99999/')
        self.assertEqual(resp_inexistente.status_code, 404)

    def test_api_publica_rechaza_escritura_sin_token(self):
        for metodo, ruta in (
            ('post', '/api/lineas/'),
            ('post', '/api/productos/'),
            ('patch', f'/api/productos/{self.producto_disponible.pk}/'),
            ('delete', f'/api/productos/{self.producto_disponible.pk}/'),
        ):
            with self.subTest(metodo=metodo, ruta=ruta):
                cliente_fn = getattr(self.client, metodo)
                resp = cliente_fn(ruta, data={'nombre': 'Cambio'}, content_type='application/json')
                self.assertIn(resp.status_code, (401, 403))

    def test_api_productos_permite_patch_solo_a_staff_y_staff_ve_no_disponibles(self):
        Usuario = get_user_model()
        cliente_api = APIClient()
        cliente = Usuario.objects.create_user(
            username='cliente_patch',
            password='Pasteleria.2026!',
        )
        staff = Usuario.objects.create_user(
            username='staff_patch',
            password='Pasteleria.2026!',
            is_staff=True,
        )
        url_producto = f'/api/productos/{self.producto_disponible.pk}/'

        sin_token = cliente_api.patch(
            url_producto,
            {'precio': 20000},
            format='json',
        )
        self.assertEqual(sin_token.status_code, 401)

        cliente_api.credentials(
            HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(cliente)}',
        )
        sin_permisos = cliente_api.patch(
            url_producto,
            {'precio': 20000},
            format='json',
        )
        self.assertEqual(sin_permisos.status_code, 403)

        cliente_api.credentials(
            HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(staff)}',
        )
        actualizado = cliente_api.patch(
            url_producto,
            {
                'precio': 20000,
                'stock': 6,
                'disponible': False,
                'nombre': 'Nombre no editable',
            },
            format='json',
        )
        self.assertEqual(actualizado.status_code, 200, actualizado.data)
        self.producto_disponible.refresh_from_db()
        self.assertEqual(self.producto_disponible.precio, 20000)
        self.assertEqual(self.producto_disponible.stock, 6)
        self.assertFalse(self.producto_disponible.disponible)
        self.assertEqual(self.producto_disponible.nombre, 'Torta de chocolate')

        detalle_staff = cliente_api.get(url_producto)
        self.assertEqual(detalle_staff.status_code, 200)
        patch_oculto_staff = cliente_api.patch(
            url_producto,
            {'stock': 7},
            format='json',
        )
        self.assertEqual(patch_oculto_staff.status_code, 200)
        self.producto_disponible.refresh_from_db()
        self.assertEqual(self.producto_disponible.stock, 7)

        lista_staff = cliente_api.get('/api/productos/')
        self.assertEqual(lista_staff.status_code, 200)
        self.assertIn(
            'Torta de chocolate',
            [producto['nombre'] for producto in lista_staff.json()],
        )

        cliente_api.credentials()
        detalle_publico = cliente_api.get(url_producto)
        self.assertEqual(detalle_publico.status_code, 404)

    def test_api_productos_staff_no_puede_usar_put_ni_delete(self):
        staff = get_user_model().objects.create_user(
            username='staff_metodos',
            password='Pasteleria.2026!',
            is_staff=True,
        )
        cliente_api = APIClient()
        cliente_api.credentials(
            HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(staff)}',
        )
        url_producto = f'/api/productos/{self.producto_disponible.pk}/'

        respuesta_put = cliente_api.put(
            url_producto,
            {'precio': 20000},
            format='json',
        )
        respuesta_delete = cliente_api.delete(url_producto)

        self.assertEqual(respuesta_put.status_code, 405)
        self.assertEqual(respuesta_delete.status_code, 405)

    def test_api_productos_permite_filtrar_por_linea_y_buscar_por_nombre_combinados(self):
        Producto.objects.create(
            nombre='Torta de frutilla',
            linea=self.linea_tortas,
            fotografia='productos/piña.jpg',
            precio=17500,
            porciones=10,
            stock=3,
            disponible=True,
        )
        Producto.objects.create(
            nombre='Galletas de chocolate',
            linea=self.linea_galletas,
            fotografia='productos/galletas.jpg',
            precio=5000,
            porciones=6,
            stock=5,
            disponible=True,
        )

        resp_linea = self.client.get(
            '/api/productos/',
            {'linea': self.linea_galletas.pk},
        )
        self.assertEqual(resp_linea.status_code, 200)
        self.assertEqual(
            [p['nombre'] for p in resp_linea.json()],
            ['Galletas de avena', 'Galletas de chocolate'],
        )

        resp_buscar = self.client.get(
            '/api/productos/',
            {'buscar': 'CHOCOLATE'},
        )
        self.assertEqual(resp_buscar.status_code, 200)
        self.assertEqual(
            [p['nombre'] for p in resp_buscar.json()],
            ['Galletas de chocolate', 'Torta de chocolate'],
        )

        resp_combinada = self.client.get(
            '/api/productos/',
            {'linea': self.linea_tortas.pk, 'buscar': 'chocolate'},
        )
        self.assertEqual(resp_combinada.status_code, 200)
        self.assertEqual(
            [p['nombre'] for p in resp_combinada.json()],
            ['Torta de chocolate'],
        )

        resp_invalida = self.client.get('/api/productos/', {'linea': 'abc'})
        self.assertEqual(resp_invalida.status_code, 200)
        self.assertEqual(resp_invalida.json(), [])


class ApiJwtTokensTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username='cliente_jwt',
            first_name='Cliente JWT',
            email='jwt@example.com',
            password='Pasteleria.2026!',
        )

    def test_obtencion_y_renovacion_de_tokens_jwt_con_duracion_de_30_minutos(self):
        from rest_framework_simplejwt.tokens import AccessToken

        resp_invalido = self.client.post(
            '/api/token/',
            data={'username': 'cliente_jwt', 'password': 'incorrecta'},
            content_type='application/json',
        )
        self.assertEqual(resp_invalido.status_code, 401)

        resp_token = self.client.post(
            '/api/token/',
            data={'username': 'cliente_jwt', 'password': 'Pasteleria.2026!'},
            content_type='application/json',
        )
        self.assertEqual(resp_token.status_code, 200)
        datos = resp_token.json()
        self.assertIn('access', datos)
        self.assertIn('refresh', datos)

        token_acceso = AccessToken(datos['access'])
        duracion_segundos = token_acceso['exp'] - token_acceso['iat']
        self.assertEqual(duracion_segundos, 30 * 60)

        resp_refresh = self.client.post(
            '/api/token/refresh/',
            data={'refresh': datos['refresh']},
            content_type='application/json',
        )
        self.assertEqual(resp_refresh.status_code, 200)
        self.assertIn('access', resp_refresh.json())


class ApiEncargosJwtTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username='cliente_api',
            first_name='Cliente',
            last_name='API',
            email='cliente-api@example.com',
            password='Pasteleria.2026!',
        )
        self.otro_usuario = get_user_model().objects.create_user(
            username='otro_cliente',
            password='Pasteleria.2026!',
        )
        self.linea = Linea.objects.create(nombre='Tortas API')
        self.producto = Producto.objects.create(
            nombre='Torta API',
            linea=self.linea,
            fotografia='productos/torta-api.jpg',
            precio=12000,
            porciones=8,
            stock=4,
            disponible=True,
        )
        self.client = APIClient()

    def autenticar(self, usuario):
        token = AccessToken.for_user(usuario)
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

    def datos_encargo(self, **cambios):
        datos = {
            'producto': self.producto.pk,
            'fecha_retiro': timezone.localdate().isoformat(),
            'cantidad': 2,
        }
        datos.update(cambios)
        return datos

    def test_api_encargos_exige_jwt_y_solo_lista_y_muestra_encargos_propios(self):
        propio = Encargo.objects.create(
            usuario=self.usuario,
            producto=self.producto,
            nombre_cliente='Cliente API',
            correo_cliente='cliente-api@example.com',
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        ajeno = Encargo.objects.create(
            usuario=self.otro_usuario,
            producto=self.producto,
            nombre_cliente='Otro cliente',
            correo_cliente='otro@example.com',
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )

        self.assertEqual(self.client.get('/api/encargos/').status_code, 401)
        respuesta_sin_token = self.client.post(
            '/api/encargos/',
            self.datos_encargo(),
            format='json',
        )
        self.assertEqual(respuesta_sin_token.status_code, 401)
        self.autenticar(self.usuario)

        listado = self.client.get('/api/encargos/')
        self.assertEqual(listado.status_code, 200)
        encargos = listado.json()
        self.assertEqual(
            [item['codigo'] for item in encargos],
            [str(propio.codigo)],
        )
        self.assertEqual(encargos[0]['id'], propio.pk)
        self.assertEqual(
            self.client.get(
                f'/api/encargos/{encargos[0]["id"]}/',
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(f'/api/encargos/{ajeno.pk}/').status_code,
            404,
        )

    def test_crear_encargo_asigna_propietario_desde_jwt_y_actualiza_stock(self):
        self.autenticar(self.usuario)

        response = self.client.post(
            '/api/encargos/',
            self.datos_encargo(usuario=self.otro_usuario.pk),
            format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        encargo = Encargo.objects.get()
        self.assertEqual(encargo.usuario, self.usuario)
        self.assertEqual(encargo.nombre_cliente, 'Cliente API')
        self.assertEqual(encargo.correo_cliente, 'cliente-api@example.com')
        self.assertEqual(encargo.total, 24000)
        self.assertEqual(response.data['producto_nombre'], 'Torta API')
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)

    def test_crear_encargo_rechaza_datos_invalidos_sin_descontar_stock(self):
        self.autenticar(self.usuario)
        agotado = Producto.objects.create(
            nombre='Producto agotado API',
            linea=self.linea,
            fotografia='productos/agotado-api.jpg',
            precio=5000,
            porciones=4,
            stock=0,
            disponible=True,
        )
        oculto = Producto.objects.create(
            nombre='Producto no disponible API',
            linea=self.linea,
            fotografia='productos/oculto-api.jpg',
            precio=5000,
            porciones=4,
            stock=2,
            disponible=False,
        )
        stock_bajo = Producto.objects.create(
            nombre='Producto con poco stock API',
            linea=self.linea,
            fotografia='productos/poco-stock-api.jpg',
            precio=5000,
            porciones=4,
            stock=1,
            disponible=True,
        )
        casos_invalidos = (
            {'cantidad': 0},
            {'cantidad': 4},
            {
                'fecha_retiro': (
                    timezone.localdate() - timedelta(days=1)
                ).isoformat(),
            },
            {'producto': agotado.pk},
            {'producto': oculto.pk},
            {'producto': stock_bajo.pk, 'cantidad': 2},
        )

        for cambios in casos_invalidos:
            with self.subTest(cambios=cambios):
                response = self.client.post(
                    '/api/encargos/',
                    self.datos_encargo(**cambios),
                    format='json',
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(Encargo.objects.count(), 0)
                self.producto.refresh_from_db()
                self.assertEqual(self.producto.stock, 4)

    def test_encargos_rechaza_metodos_no_habilitados(self):
        self.autenticar(self.usuario)
        detalle_url = '/api/encargos/1/'

        for metodo, url in (
            ('put', detalle_url),
            ('patch', detalle_url),
            ('delete', detalle_url),
        ):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(
                    url,
                    data={},
                    format='json',
                )
                self.assertEqual(response.status_code, 405)
