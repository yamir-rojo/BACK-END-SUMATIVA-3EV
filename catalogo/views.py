from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render

from .forms import EncargoForm, RegistroUsuarioForm
from .models import Encargo, Linea, Producto


def registro(request):
    if request.user.is_authenticated:
        return redirect('catalogo:inicio')

    if request.method == 'POST':
        formulario = RegistroUsuarioForm(request.POST)
        if formulario.is_valid():
            usuario = formulario.save()
            login(request, usuario)
            messages.success(request, 'Tu cuenta fue creada correctamente.')
            return redirect('catalogo:inicio')
    else:
        formulario = RegistroUsuarioForm()

    return render(
        request,
        'catalogo/registro.html',
        {'formulario': formulario},
    )


def inicio(request):
    productos = Producto.objects.filter(disponible=True).select_related('linea')
    busqueda = request.GET.get('q', '').strip()
    linea_id = request.GET.get('linea', '').strip()
    linea_seleccionada = None

    if busqueda:
        productos = productos.filter(nombre__icontains=busqueda)

    if linea_id:
        if linea_id.isdecimal():
            linea_seleccionada = int(linea_id)
            productos = productos.filter(linea_id=linea_seleccionada)
        else:
            productos = productos.none()

    return render(
        request,
        'catalogo/inicio.html',
        {
            'productos': productos,
            'lineas': Linea.objects.all(),
            'busqueda': busqueda,
            'linea_seleccionada': linea_seleccionada,
        },
    )


def detalle_producto(request, pk):
    producto = get_object_or_404(
        Producto.objects.select_related('linea'),
        pk=pk,
        disponible=True,
    )
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        formulario = EncargoForm(request.POST, producto=producto)
        if formulario.is_valid():
            cantidad = formulario.cleaned_data['cantidad']
            with transaction.atomic():
                stock_descontado = Producto.objects.filter(
                    pk=producto.pk,
                    disponible=True,
                    stock__gte=cantidad,
                ).update(stock=F('stock') - cantidad)
                if stock_descontado:
                    encargo = formulario.save(commit=False)
                    encargo.producto = producto
                    encargo.usuario = request.user
                    encargo.nombre_cliente = (
                        request.user.get_full_name() or request.user.username
                    )
                    encargo.correo_cliente = request.user.email
                    encargo.save()

            if stock_descontado:
                return redirect(
                    'catalogo:comprobante_encargo',
                    codigo=encargo.codigo,
                )

            producto = get_object_or_404(
                Producto.objects.select_related('linea'),
                pk=producto.pk,
                disponible=True,
            )
            formulario.add_error(
                'cantidad',
                f'Solo hay {producto.stock} unidades disponibles.',
            )
    else:
        formulario = EncargoForm(producto=producto)

    return render(
        request,
        'catalogo/detalle_producto.html',
        {'producto': producto, 'formulario': formulario},
    )


@login_required
def mis_encargos(request):
    encargos = (
        Encargo.objects.filter(usuario=request.user)
        .select_related('producto')
        .order_by('-fecha_hora', '-pk')
    )
    return render(
        request,
        'catalogo/mis_encargos.html',
        {'encargos': encargos},
    )


@login_required
def comprobante_encargo(request, codigo):
    encargo = get_object_or_404(
        Encargo.objects.select_related('producto'),
        codigo=codigo,
        usuario=request.user,
    )
    return render(
        request,
        'catalogo/comprobante_encargo.html',
        {'encargo': encargo, 'total': encargo.total},
    )
