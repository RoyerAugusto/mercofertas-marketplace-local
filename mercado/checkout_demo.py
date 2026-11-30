import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .models import ItemCarrito, Pedido, Producto


@login_required
@require_http_methods(['GET', 'POST'])
def pasarela_demo(request):
    if not settings.PAGO_DEMO_LOCAL:
        messages.info(request, 'La pasarela académica solo está habilitada en el entorno local.')
        return redirect('carrito')
    items = list(ItemCarrito.objects.filter(
        comprador=request.user, precio_unitario_acordado__isnull=True
    ).select_related('producto'))
    total = sum((item.subtotal() for item in items if item.producto.esta_publicado()), Decimal('0'))
    if request.method == 'GET':
        return render(request, 'checkout_demo.html', {'items': items, 'total': total})
    if not items:
        messages.warning(request, 'Agrega productos al carrito antes de pagar.')
        return redirect('carrito')
    metodo = request.POST.get('metodo_pago', 'TARJETA')
    if metodo not in {'TARJETA', 'YAPE_PLIN'}:
        messages.error(request, 'Selecciona un método de pago válido.')
        return redirect('pasarela_pago')
    codigo = f'DEMO-{uuid.uuid4().hex[:12].upper()}'
    with transaction.atomic():
        bloqueados = {
            p.pk: p for p in Producto.objects.select_for_update().filter(pk__in=[i.producto_id for i in items])
        }
        for item in items:
            producto = bloqueados.get(item.producto_id)
            if not producto or not producto.esta_publicado() or producto.stock < item.cantidad:
                messages.error(request, f'No hay stock suficiente de {item.producto.nombre}.')
                return redirect('carrito')
        for item in items:
            producto = bloqueados[item.producto_id]
            precio = item.precio_aplicado()
            Pedido.objects.create(
                comprador=request.user,
                producto=producto,
                cantidad=item.cantidad,
                precio_unitario=precio,
                total=precio * item.cantidad,
                direccion_entrega='Recojo en el puesto del mercado',
                ciudad_destino='Arequipa',
                metodo_pago=metodo,
                estado_pago='SIMULADO',
                codigo_transaccion=codigo,
                estado='CONFIRMADO',
            )
            producto.stock -= item.cantidad
            producto.disponible = producto.stock > 0
            producto.save(update_fields=['stock', 'disponible'])
        ItemCarrito.objects.filter(pk__in=[i.pk for i in items]).delete()
    messages.success(request, 'Pago de demostración aprobado. No se realizó ningún cobro real.')
    return redirect(reverse('comprobante_pago', args=[codigo]))
