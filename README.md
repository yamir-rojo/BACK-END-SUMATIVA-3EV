# Pastelería — Taller final TI3041

Aplicación Django para administrar una pastelería, mostrar un catálogo público y
gestionar encargos asociados a cuentas. Incluye una API REST con autenticación
JWT.

## Sitio publicado

[https://pablorojas1327.pythonanywhere.com/](https://pablorojas1327.pythonanywhere.com/)

## Integrantes

- **Pablo Rojas**
- **Yamir Rojo**

## Aportes

- **Yamir Rojo:** entorno y proyecto, datos del sistema e imágenes.
- **Pablo Rojas:** administración, catálogo, encargos y control de stock,
  cuentas de usuario, API JWT, seguridad y despliegue.

## Ejecución local en Windows

Desde PowerShell, en la carpeta del proyecto:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

El sitio queda disponible en `http://127.0.0.1:8000/`. La base de datos
`db.sqlite3` incluye datos de prueba. Para ejecutar las pruebas:

```powershell
python manage.py test catalogo
```

En producción, configura `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
`DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS` en el entorno del
servidor. No uses la clave de desarrollo como clave de producción.

## Usuarios de prueba

| Usuario | Permisos | Datos de prueba |
|---|---|---|
| `admin` | Staff y superusuario | Administración completa |
| `cocina` | Staff, grupo `Cocina` | Permisos del grupo de cocina |
| `cliente1` | Cliente | Encargos asociados a su cuenta |
| `cliente2` | Cliente | Al menos dos encargos asociados a su cuenta |

Las contraseñas de evaluación se entregan por un canal privado y no se incluyen
en este repositorio.

## API REST

La API publicada usa la URL `https://pablorojas1327.pythonanywhere.com`. Los
ejemplos siguientes están escritos para PowerShell y usan la instancia local
por defecto; cambia `$BASE_URL` a la URL publicada para consultar producción.
Las peticiones `POST` y `PATCH` modifican datos, por lo que se recomienda
probarlas localmente.

```powershell
$BASE_URL = "http://127.0.0.1:8000"
```

| Método | Ruta | Autenticación | Ejemplo `curl.exe` |
|---|---|---|---|
| GET | `/api/lineas/` | Pública | `curl.exe "$BASE_URL/api/lineas/"` |
| GET | `/api/productos/` | Pública | `curl.exe "$BASE_URL/api/productos/"` |
| GET | `/api/productos/7/` | Pública | `curl.exe "$BASE_URL/api/productos/7/"` |
| POST | `/api/token/` | Usuario y contraseña en JSON | `curl.exe -X POST "$BASE_URL/api/token/" -H "Content-Type: application/json" -d '{"username":"cliente1","password":"REEMPLAZAR_CON_CLAVE"}'` |
| POST | `/api/token/refresh/` | Token `refresh` en el JSON | `curl.exe -X POST "$BASE_URL/api/token/refresh/" -H "Content-Type: application/json" -d $refreshBody` |
| GET | `/api/encargos/` | JWT de usuario autenticado | `curl.exe "$BASE_URL/api/encargos/" -H "Authorization: Bearer $ACCESS_TOKEN"` |
| GET | `/api/encargos/3/` | JWT; solo muestra encargos propios | `curl.exe "$BASE_URL/api/encargos/3/" -H "Authorization: Bearer $ACCESS_TOKEN"` |
| POST | `/api/encargos/` | JWT de usuario autenticado | `curl.exe -X POST "$BASE_URL/api/encargos/" -H "Authorization: Bearer $ACCESS_TOKEN" -H "Content-Type: application/json" -d $encargoBody` |
| PATCH | `/api/productos/7/` | JWT de usuario staff | `curl.exe -X PATCH "$BASE_URL/api/productos/7/" -H "Authorization: Bearer $STAFF_ACCESS_TOKEN" -H "Content-Type: application/json" -d $productoBody` |

Para obtener los tokens de un cliente, reemplaza `REEMPLAZAR_CON_CLAVE` por la
contraseña entregada para la evaluación:

```powershell
$tokens = (curl.exe -sS -X POST "$BASE_URL/api/token/" `
    -H "Content-Type: application/json" `
    -d '{"username":"cliente1","password":"REEMPLAZAR_CON_CLAVE"}' |
    ConvertFrom-Json)
$ACCESS_TOKEN = $tokens.access
$REFRESH_TOKEN = $tokens.refresh
$refreshBody = @{ refresh = $REFRESH_TOKEN } | ConvertTo-Json -Compress
```

Para crear un encargo de prueba, usa un producto disponible y una fecha futura:

```powershell
$encargoBody = @{
    producto = 6
    fecha_retiro = (Get-Date).AddDays(1).ToString('yyyy-MM-dd')
    cantidad = 1
} | ConvertTo-Json -Compress
```

Para probar `PATCH`, inicia sesión con una cuenta staff, copia su token en
`$STAFF_ACCESS_TOKEN` y prepara los campos editables:

```powershell
$productoBody = @{
    precio = 12000
    stock = 8
    disponible = $true
} | ConvertTo-Json -Compress
```

Los detalles de encargos reciben el identificador numérico interno del
encargo. El serializer de respuesta publica `codigo` (UUID), pero actualmente
no incluye ese identificador numérico.

### Comportamiento y permisos

- El catálogo y las líneas se pueden consultar sin token. El catálogo público
  solo muestra productos disponibles.
- `POST /api/token/` devuelve `access` y `refresh`. El token de acceso dura
  30 minutos; el de renovación, un día.
- Las rutas de encargos requieren `Authorization: Bearer <access>`. Cada cuenta
  solo puede consultar sus propios encargos.
- Al crear un encargo, `cantidad` debe estar entre 1 y 3; la fecha no puede
  estar en el pasado y el producto debe estar disponible y tener stock.
- Solo una cuenta staff puede usar `PATCH` en productos. Se pueden modificar
  `precio`, `stock` y `disponible`; `PUT` y `DELETE` no están habilitados.
- Los encargos no permiten `PUT`, `PATCH` ni `DELETE`.
- La API responde `401` si falta autenticación, `403` si el usuario autenticado
  no tiene permisos, `404` para recursos inexistentes o ajenos y `405` para
  métodos no habilitados.
