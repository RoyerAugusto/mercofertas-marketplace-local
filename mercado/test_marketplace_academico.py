import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Categoria, ItemCarrito, Pedido, PerfilUsuario, Producto, Puesto


class ApiProductosTests(TestCase):
    def setUp(self):
        self.vendedor = User.objects.create_user('vendedor_api', password='clave-segura-123')
        self.otro = User.objects.create_user('otro_api', password='clave-segura-123')
        PerfilUsuario.objects.create(usuario=self.vendedor, rol='PRODUCTOR')
        PerfilUsuario.objects.create(usuario=self.otro, rol='COMPRADOR')
        Puesto.objects.create(
            vendedor=self.vendedor, nombre='Mercado San Camilo', numero='10',
            latitud=Decimal('-16.398900'), longitud=Decimal('-71.536900'),
        )
        self.categoria = Categoria.objects.create(nombre='Verduras API')
        self.producto = Producto.objects.create(
            productor=self.vendedor, categoria=self.categoria, nombre='Tomate API',
            descripcion='Tomate de prueba', precio=Decimal('3.50'), stock=12,
            unidad='KG', origen='Mercado San Camilo',
        )

    def test_busqueda_ajax_devuelve_datos_dinamicos(self):
        respuesta = self.client.get(reverse('productos_api'), {'q': 'tomate'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['productos'][0]['nombre'], 'Tomate API')
        self.assertEqual(self.client.get(reverse('productos_api'), {'q': 'quinua'}).json()['total'], 0)

    def test_crud_completo_con_validacion_y_propiedad(self):
        self.client.force_login(self.vendedor)
        crear = self.client.post(reverse('productos_api'), data=json.dumps({
            'nombre': 'Lechuga API', 'descripcion': 'Unidad', 'precio': '2.20',
            'stock': 8, 'categoria_id': self.categoria.pk,
        }), content_type='application/json')
        self.assertEqual(crear.status_code, 201)
        producto_id = crear.json()['producto']['id']
        detalle = reverse('producto_api', args=[producto_id])
        self.assertEqual(self.client.get(detalle).status_code, 200)
        actualizar = self.client.patch(detalle, data=json.dumps({'precio': '2.00', 'stock': 5}), content_type='application/json')
        self.assertEqual(actualizar.status_code, 200)
        self.assertEqual(actualizar.json()['producto']['stock'], 5)
        invalido = self.client.patch(detalle, data=json.dumps({'precio': '-1'}), content_type='application/json')
        self.assertEqual(invalido.status_code, 400)
        self.client.force_login(self.otro)
        self.assertEqual(self.client.delete(detalle).status_code, 403)
        self.client.force_login(self.vendedor)
        self.assertEqual(self.client.delete(detalle).status_code, 204)
        self.assertFalse(Producto.objects.filter(pk=producto_id).exists())


@override_settings(PAGO_DEMO_LOCAL=True)
class PasarelaDemoTests(TestCase):
    def setUp(self):
        self.vendedor = User.objects.create_user('vende_pago_demo', password='clave-segura-123')
        self.comprador = User.objects.create_user('compra_pago_demo', password='clave-segura-123')
        PerfilUsuario.objects.create(usuario=self.vendedor, rol='PRODUCTOR')
        PerfilUsuario.objects.create(usuario=self.comprador, rol='COMPRADOR')
        Puesto.objects.create(
            vendedor=self.vendedor, nombre='Mercado de prueba',
            latitud=Decimal('-16.398900'), longitud=Decimal('-71.536900'),
        )
        categoria = Categoria.objects.create(nombre='Frutas pago demo')
        self.producto = Producto.objects.create(
            productor=self.vendedor, categoria=categoria, nombre='Mandarina demo',
            descripcion='Caja local', precio=Decimal('4.00'), stock=10,
            unidad='KG', origen='Mercado de prueba',
        )
        ItemCarrito.objects.create(comprador=self.comprador, producto=self.producto, cantidad=3)

    def test_pago_simulado_crea_pedido_reduce_stock_y_vacia_carrito(self):
        self.client.force_login(self.comprador)
        respuesta = self.client.post(reverse('pasarela_pago'), {'metodo_pago': 'TARJETA'})
        pedido = Pedido.objects.get()
        self.assertRedirects(respuesta, reverse('comprobante_pago', args=[pedido.codigo_transaccion]))
        self.assertEqual((pedido.estado_pago, pedido.total), ('SIMULADO', Decimal('12.00')))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 7)
        self.assertFalse(ItemCarrito.objects.exists())
