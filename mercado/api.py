import json
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Categoria, PerfilUsuario, Producto, Puesto


def _json_body(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _producto_json(producto, usuario=None):
    lugar = producto.lugar()
    return {
        'id': producto.pk,
        'nombre': producto.nombre,
        'descripcion': producto.descripcion,
        'precio': str(producto.precio_actual()),
        'precio_regular': str(producto.precio),
        'stock': producto.stock,
        'unidad': producto.unidad,
        'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
        'categoria_id': producto.categoria_id,
        'mercado': lugar.nombre if lugar else '',
        'imagen': producto.url_imagen(),
        'en_oferta': producto.oferta_activa(),
        'frescura': producto.texto_frescura(),
        'detalle_url': f'/producto/{producto.pk}/',
        'es_mio': bool(usuario and usuario.is_authenticated and producto.productor_id == usuario.id),
    }


def _validar_producto(datos, parcial=False):
    errores = {}
    limpio = {}
    if not parcial or 'nombre' in datos:
        nombre = str(datos.get('nombre', '')).strip()
        if not 2 <= len(nombre) <= 120:
            errores['nombre'] = 'Escribe un nombre de 2 a 120 caracteres.'
        else:
            limpio['nombre'] = nombre
    if not parcial or 'precio' in datos:
        try:
            precio = Decimal(str(datos.get('precio', '')))
            if precio <= 0 or precio > Decimal('999999.99'):
                raise InvalidOperation
            limpio['precio'] = precio
        except (InvalidOperation, ValueError):
            errores['precio'] = 'El precio debe ser un número mayor que cero.'
    if not parcial or 'stock' in datos:
        try:
            stock = int(datos.get('stock', 0))
            if stock < 0 or stock > 1000000:
                raise ValueError
            limpio['stock'] = stock
        except (TypeError, ValueError):
            errores['stock'] = 'El stock debe ser un número entero entre 0 y 1000000.'
    if 'descripcion' in datos or not parcial:
        limpio['descripcion'] = str(datos.get('descripcion', '')).strip()[:1000]
    if 'categoria_id' in datos or not parcial:
        categoria_id = str(datos.get('categoria_id', '')).strip()
        if not categoria_id.isdecimal() or not Categoria.objects.filter(pk=int(categoria_id)).exists():
            errores['categoria_id'] = 'Selecciona una categoría válida.'
        else:
            limpio['categoria_id'] = int(categoria_id)
    return limpio, errores


def marketplace_react(request):
    perfil = PerfilUsuario.objects.filter(usuario=request.user).first() if request.user.is_authenticated else None
    puede_gestionar = bool(perfil and perfil.rol == 'PRODUCTOR' and Puesto.objects.filter(vendedor=request.user).exists())
    return render(request, 'marketplace_react.html', {'puede_gestionar': puede_gestionar})


@require_http_methods(['GET', 'POST'])
def productos_api(request):
    if request.method == 'GET':
        texto = request.GET.get('q', '').strip()[:100]
        productos = Producto.objects.publicados().select_related(
            'categoria', 'productor__puesto', 'productor__perfil', 'ubicacion'
        )
        if texto:
            from django.db.models import Q
            productos = productos.filter(
                Q(nombre__icontains=texto) | Q(descripcion__icontains=texto)
                | Q(categoria__nombre__icontains=texto) | Q(productor__puesto__nombre__icontains=texto)
            )
        datos = [_producto_json(p, request.user) for p in productos.order_by('-fecha_publicacion')[:60]]
        return JsonResponse({
            'productos': datos,
            'total': len(datos),
            'categorias': list(Categoria.objects.order_by('nombre').values('id', 'nombre')),
        })

    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Inicia sesión como vendedor para publicar.'}, status=401)
    perfil = PerfilUsuario.objects.filter(usuario=request.user, rol='PRODUCTOR').first()
    puesto = Puesto.objects.filter(vendedor=request.user).first()
    if not perfil or not puesto:
        return JsonResponse({'error': 'Configura primero tu cuenta de vendedor y tu puesto.'}, status=403)
    datos = _json_body(request)
    if datos is None:
        return JsonResponse({'error': 'El cuerpo debe ser JSON válido.'}, status=400)
    limpio, errores = _validar_producto(datos)
    if errores:
        return JsonResponse({'error': 'Revisa los datos enviados.', 'campos': errores}, status=400)
    with transaction.atomic():
        producto = Producto.objects.create(
            productor=request.user,
            unidad='UNIDAD',
            origen=puesto.nombre[:120],
            disponible=limpio['stock'] > 0,
            **limpio,
        )
    return JsonResponse({'producto': _producto_json(producto, request.user)}, status=201)


@require_http_methods(['GET', 'PUT', 'PATCH', 'DELETE'])
def producto_api(request, producto_id):
    producto = get_object_or_404(
        Producto.objects.select_related('categoria', 'productor__puesto', 'productor__perfil', 'ubicacion'),
        pk=producto_id,
    )
    if request.method == 'GET':
        if not producto.esta_publicado() and producto.productor_id != getattr(request.user, 'id', None):
            return JsonResponse({'error': 'Producto no disponible.'}, status=404)
        return JsonResponse({'producto': _producto_json(producto, request.user)})
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Debes iniciar sesión.'}, status=401)
    if producto.productor_id != request.user.id:
        return JsonResponse({'error': 'Solo el vendedor propietario puede modificar este producto.'}, status=403)
    if request.method == 'DELETE':
        producto.delete()
        return JsonResponse({}, status=204)
    datos = _json_body(request)
    if datos is None:
        return JsonResponse({'error': 'El cuerpo debe ser JSON válido.'}, status=400)
    limpio, errores = _validar_producto(datos, parcial=request.method == 'PATCH')
    if errores:
        return JsonResponse({'error': 'Revisa los datos enviados.', 'campos': errores}, status=400)
    for campo, valor in limpio.items():
        setattr(producto, campo, valor)
    if 'stock' in limpio:
        producto.disponible = limpio['stock'] > 0
    producto.save()
    return JsonResponse({'producto': _producto_json(producto, request.user)})
