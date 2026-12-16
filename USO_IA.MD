El requerimiento 1, está correcto? 

r:parcialmente correcta

y ahora?

r: falta agregarla a installed_apps

y ahora está lista?

r: sí

"en producto, el sistema registra al menos 8 datos, entre, su línea, fotografía del producto, el precio en pesos, la cantidad de porciones, si es apto para celiacos, el stock y si está disponible para la venta."

para el requerimiento 3 se utilizó chatgpt para configurar las fotografías de los productos, con ImageField y pillow, y la configuración de media en settings y urls.

r: se instalaron las dependencias, se aplicó la migración y se probó subir una imagen desde el admin y verla.

intenté recuperar el chat de copilot que realicé en el laboratorio en la universidad, pero no lo tengo y no pude recuperarlo.

parte terminada de yamir.


Pablo Rojas

en que parte: requerimiento 4. Panel De Administracion

herramienta de IA: copilot

para que: se utilizo IA para ayudarme a integrar los filtros de producto especificamente en el de filtrar por línea y por si es apto para celíacos, y buscar por nombre. y tambien en el filtro de encargos especificamente en el filtro por producto y por fecha de retiro, y buscar por nombre o correo.

Pablo Rojas

en que parte: requerimiento 5. Catálogo público

herramienta de IA: copilot

para que: se utilizo IA para ayudarme a programar la lógica en la vista que permite usar la búsqueda por nombre y el filtro por línea al mismo tiempo, y para entender cómo configurar correctamente la respuesta de error 404 cuando un producto no existe o no está disponible.

Pablo Rojas

en que parte: requerimiento 6. Encargo público, control de stock y comprobante

herramienta de IA: copilot

para que: se utilizo IA para guiarme en cómo hacer la validación personalizada en el formulario para que la fecha de retiro no sea anterior al día de hoy, y para consultar la lógica de cómo descontar el stock del producto automáticamente justo al momento de guardar el encargo en la base de datos.

Pablo Rojas

en que parte: requerimiento 6. Encargo público, control de stock y comprobante

herramienta de IA: copilot

para que: se utilizo IA para darme ideas de cómo evitar que se duplique el encargo y se descuente el stock de nuevo si el usuario recarga la página del comprobante por accidente.

Pablo Rojas

en que parte: requerimiento 7. Usuarios y datos de prueba

herramienta de IA: copilot

para que: se utilizo IA para recordar los comandos de terminal necesarios para cambiar la contraseña del superusuario, y para aclarar cómo asignar permisos de solo lectura al grupo Cocina sin darles acceso total de administrador.


---

## Taller Final: Pastelería con cuentas, API REST y despliegue

### Yamir Rojo

#### 1. Cuentas de usuario y manejo de sesiones en el sitio (Requerimiento 1)
- **Herramienta de IA:** Antigravity (Gemini) como copiloto de apoyo.
- **En qué parte:** `catalogo/forms.py` (`RegistroUsuarioForm`), `catalogo/views.py` (`registro`), `catalogo/urls.py`, `pasteleria/settings.py` y plantillas `registro.html`, `login.html` y `base.html`.
- **Para qué se usó:** Consultar cómo extender `UserCreationForm` de Django para exigir nombre y correo obligatorio sin perder los validadores de contraseña (`AUTH_PASSWORD_VALIDATORS`), y estructurar `LoginView`, `LogoutView` y el menú condicional en la plantilla base según `user.is_authenticated`.
- **Qué se aceptó y qué se ajustó:** Se aceptó heredar de `UserCreationForm` y usar las vistas de autenticación nativas de Django. Se ajustó la validación `clean_email` usando `email__iexact` y `.lower()` en lugar de una comparación exacta para evitar que dos cuentas registren el mismo correo variando mayúsculas y minúsculas, y se implementó el botón de cerrar sesión mediante un formulario `POST` con `csrf_token` para compatibilidad con Django 6.1.

#### 2. Encargos asociados a la cuenta, Mis encargos y protección de comprobantes (Requerimiento 2)
- **Herramienta de IA:** Antigravity (Gemini) como copiloto de apoyo.
- **En qué parte:** `catalogo/models.py` (`Encargo`), `catalogo/migrations/0004_encargo_usuario.py`, `catalogo/admin.py` (`EncargoAdmin`), `catalogo/forms.py` (`EncargoForm`), `catalogo/views.py` (`detalle_producto`, `mis_encargos`, `comprobante_encargo`), `detalle_producto.html`, `mis_encargos.html` y `comprobante_encargo.html`.
- **Para qué se usó:** Guiar la creación de la migración en tres pasos para agregar la clave foránea `usuario` al modelo `Encargo` conservando los encargos previos de la Sumativa 3, redirigir al inicio de sesión conservando la ruta de retorno (`?next=`) cuando alguien intenta encargar sin sesión, listar los encargos propios ordenados por fecha con su total en pesos chilenos y bloquear el acceso a comprobantes de otras cuentas.
- **Qué se aceptó y qué se ajustó:** Se aceptó filtrar el `queryset` en `get_object_or_404(Encargo, codigo=codigo, usuario=request.user)` para responder error `404` ante comprobantes ajenos (evitando ataques IDOR). En la migración `0004_encargo_usuario.py` se ajustó la función `RunPython` para que solo cree/asigne la cuenta de prueba `cliente1` si existen encargos previos sin usuario, evitando contaminar la base de datos vacía durante la ejecución de `manage.py test`.

#### 3. API REST pública de lectura con filtros combinables (Requerimiento 3)
- **Herramienta de IA:** Antigravity (Gemini) como copiloto de apoyo.
- **En qué parte:** `catalogo/serializers.py` (`LineaSerializer`, `ProductoSerializer`), `catalogo/api_views.py` (`LineaViewSet`, `ProductoViewSet`), `catalogo/api_urls.py` y `pasteleria/urls.py`.
- **Para qué se usó:** Configurar Django REST Framework, serializar los productos disponibles mostrando el nombre legible de la línea, el campo calculado `agotado` y la URL completa de `fotografia`, y aplicar los parámetros de consulta `?linea=` y `?buscar=` combinados en `get_queryset()`.
- **Qué se aceptó y qué se ajustó:** En lugar de usar `ModelViewSet` (que expondría creación, edición y borrado), se decidió componer los ViewSets únicamente con `ListModelMixin`, `RetrieveModelMixin` y `GenericViewSet` junto a `IsAuthenticatedOrReadOnly`, rechazando escrituras sin token y evitando habilitar `DELETE`. Además, se validó con `isdecimal()` el parámetro `linea` para devolver una lista vacía en vez de un error 500 si se envía texto no numérico.

#### 4. Inicio de API privada: configuración de tokens JWT y pruebas automatizadas (Inicio Requerimiento 4)
- **Herramienta de IA:** Antigravity (Gemini) como copiloto de apoyo.
- **En qué parte:** `pasteleria/settings.py` (`REST_FRAMEWORK`, `SIMPLE_JWT`), `catalogo/api_urls.py` (`/api/token/` y `/api/token/refresh/`), `requirements.txt` y `catalogo/tests.py`.
- **Para qué se usó:** Configurar `djangorestframework-simplejwt` como clase de autenticación de la API con una duración máxima de 30 minutos para el token de acceso (`ACCESS_TOKEN_LIFETIME`) y apoyar la redacción de pruebas unitarias en `catalogo/tests.py` para verificar cuentas, sesiones, encargos propios, API pública y tokens JWT.
- **Qué se aceptó y qué se ajustó:** Se configuró `JWTAuthentication` exclusivamente en `REST_FRAMEWORK` manteniendo las sesiones de Django intactas para las vistas HTML y el panel `/admin/`, comprobando mediante pruebas que un intento sin credenciales o inválido en rutas JWT responde código `401`.

### Pablo Rojas

#### 5. API privada y permisos para actualizar productos (Requerimiento 4)
- **Herramienta de IA:** Copilot como apoyo durante la implementación.
- **En qué parte:** `catalogo/serializers.py` (`EncargoSerializer`), `catalogo/api_views.py` (`EncargoViewSet`, `EsStaffOSoloLectura` y `ProductoViewSet`), `catalogo/api_urls.py` y `catalogo/tests.py`.
- **Para qué se usó:** Apoyar la implementación de encargos protegidos con JWT, sus validaciones y el descuento de stock, además de restringir la actualización de productos al personal staff.
- **Qué se aceptó y qué se ajustó:** Se tomaron sugerencias de Copilot como punto de partida y se adaptaron a las clases y rutas existentes. Pablo definió los comportamientos esperados según el enunciado, revisó las propuestas y solicitó ajustes; los resultados se contrastaron con pruebas automatizadas.

#### 6. Configuración de seguridad y datos de prueba (Requerimientos 6 y 7)
- **Herramienta de IA:** Copilot como apoyo.
- **En qué parte:** `pasteleria/settings.py`, `.gitignore` y la base de datos `db.sqlite3`.
- **Para qué se usó:** Recibir orientación para configurar los ajustes de Django mediante variables de entorno y preparar las cuentas y encargos de prueba requeridos.
- **Qué se aceptó y qué se ajustó:** Se adaptaron las variables de clave, depuración, hosts y orígenes CSRF al proyecto. También se revisaron los roles y los encargos de las cuentas de prueba en la base de datos local.

#### 7. Despliegue HTTPS y documentación de la API (Requerimientos 5 y 7)
- **Herramienta de IA:** Copilot como apoyo.
- **En qué parte:** Configuración del sitio en PythonAnywhere y `README.md`.
- **Para qué se usó:** Consultar los pasos de despliegue, HTTPS y configuración de archivos estáticos y multimedia, y estructurar la documentación de la URL pública y las rutas de la API con ejemplos `curl`.
- **Qué se aceptó y qué se ajustó:** Copilot ayudó con una guía y una estructura inicial; Pablo adaptó la documentación al dominio del proyecto, realizó el despliegue y comprobó el sitio publicado.
