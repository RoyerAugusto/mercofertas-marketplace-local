from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from mercado.models import Categoria, PerfilUsuario, Producto, Puesto


PRODUCTOS = [
    ('Tomate italiano', 'Hortalizas y Verduras', '3.80', 35, 'KG', 'Tomates maduros disponibles para compra por kilo.', 'tomate.jpg'),
    ('Papa amarilla', 'Tubérculos y Raíces', '4.50', 42, 'KG', 'Papa seleccionada para cocina y restaurantes.', 'papa_amarilla.jpg'),
    ('Mandarina de valle', 'Frutas de Estación', '3.20', 28, 'KG', 'Mandarina dulce de temporada.', 'mandarina.jpg'),
    ('Quinua blanca', 'Granos y Cereales', '9.50', 18, 'KG', 'Quinua limpia y lista para preparar.', 'quinua_blanca.jpg'),
    ('Zanahoria fresca', 'Hortalizas y Verduras', '2.80', 30, 'KG', 'Zanahoria por kilo, cosecha reciente.', 'zanahoria.jpg'),
    ('Rocoto arequipeño', 'Ajíes, Rocotos y Condimentos', '5.00', 16, 'KG', 'Rocoto rojo para adobos y rellenos.', 'tomate.jpg'),
    ('Queso fresco', 'Lácteos y Quesos', '15.00', 12, 'UNIDAD', 'Queso fresco vendido por unidad.', 'palta_hass.jpg'),
    ('Huevos de granja', 'Huevos y Animales Menores', '9.00', 20, 'DOCENA', 'Docena de huevos seleccionados.', 'mandarina.jpg'),
]


class Command(BaseCommand):
    help = 'Crea cuentas y productos para la exposición local.'

    def handle(self, *args, **options):
        vendedor, _ = User.objects.get_or_create(username='vendedor_demo', defaults={
            'first_name': 'María', 'last_name': 'Quispe', 'email': 'vendedor@demo.local',
        })
        vendedor.set_password('DemoMercado2026')
        vendedor.save()
        PerfilUsuario.objects.update_or_create(usuario=vendedor, defaults={'rol': 'PRODUCTOR', 'es_demo': True})
        Puesto.objects.update_or_create(vendedor=vendedor, defaults={
            'nombre': 'Mercado Mayorista Señor de Huanca', 'numero': '12',
            'referencia': 'Zona de verduras', 'direccion': 'Vía de Evitamiento, Cerro Colorado',
            'latitud': Decimal('-16.344500'), 'longitud': Decimal('-71.607000'),
            'efectivo': True, 'tarjeta': True, 'yape_plin': True,
        })
        comprador, _ = User.objects.get_or_create(username='comprador_demo', defaults={
            'first_name': 'Carlos', 'last_name': 'Mamani', 'email': 'comprador@demo.local',
        })
        comprador.set_password('DemoMercado2026')
        comprador.save()
        PerfilUsuario.objects.update_or_create(usuario=comprador, defaults={'rol': 'COMPRADOR', 'es_demo': True})
        for indice, (nombre, categoria_nombre, precio, stock, unidad, descripcion, imagen) in enumerate(PRODUCTOS):
            categoria, _ = Categoria.objects.get_or_create(nombre=categoria_nombre)
            Producto.objects.update_or_create(productor=vendedor, nombre=nombre, defaults={
                'categoria': categoria, 'descripcion': descripcion, 'precio': Decimal(precio),
                'stock': stock, 'unidad': unidad, 'origen': 'Arequipa', 'disponible': True,
                'imagen_url': f'/static/imagenes/{imagen}',
                'en_oferta': indice in {0, 2},
                'precio_oferta': Decimal(precio) - Decimal('0.80') if indice in {0, 2} else None,
                'oferta_pendiente_pago': False,
                'tipo_oferta': 'PREMIUM' if indice in {0, 2} else 'NORMAL',
            })
        self.stdout.write(self.style.SUCCESS(
            'Demo lista. Usuarios: vendedor_demo y comprador_demo. Contraseña: DemoMercado2026'
        ))
