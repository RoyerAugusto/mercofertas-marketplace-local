"""Prepara solo esta distribucion academica, sin conexiones a produccion."""
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    os.chdir(ROOT)
    if sys.version_info < (3, 12):
        raise SystemExit('Se requiere Python 3.12 o superior.')
    env = ROOT / '.env'
    if not env.exists():
        env.write_text(
            'DEBUG=True\nSECRET_KEY=' + secrets.token_urlsafe(64) + '\n'
            'ALLOWED_HOSTS=localhost,127.0.0.1,[::1]\n'
            'DATOS_DEMO_AUTOMATICOS=True\nPAGO_DEMO_LOCAL=True\n'
            'VERIFICACION_OBLIGATORIA=False\nSERVIR_ARCHIVOS=True\n'
            'SITIO_URL=http://127.0.0.1:8000\n'
            'GOOGLE_CLIENT_ID=\nGOOGLE_CLIENT_SECRET=\nGOOGLE_MAPS_API_KEY=\n'
            'MERCADOPAGO_ACCESS_TOKEN=\nMERCADOPAGO_WEBHOOK_SECRET=\n'
            'EMAIL_HOST_USER=\nEMAIL_HOST_PASSWORD=\n', encoding='utf-8')
    subprocess.run([sys.executable, 'manage.py', 'check'], check=True)
    subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], check=True)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agro_comercial.settings')
    import django
    django.setup()
    from django.conf import settings
    if not settings.DEBUG or not settings.PAGO_DEMO_LOCAL:
        raise SystemExit('La configuracion existente no es de demo local. Revisa .env.')
    if settings.MERCADOPAGO_ACCESS_TOKEN or settings.EMAIL_HOST_PASSWORD:
        raise SystemExit('Retira credenciales reales: este paquete es para demostracion.')
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import transaction
    from mercado.models import PerfilUsuario, Puesto, Categoria, Producto
    from django.utils import timezone
    from datetime import timedelta
    with transaction.atomic():
        users = {}
        for name, role in [('vendedor_demo', 'PRODUCTOR'), ('comprador_demo', 'COMPRADOR')]:
            user, created = User.objects.get_or_create(username=name, defaults={'first_name': 'Demo', 'email': name+'@example.com'})
            if created:
                user.set_password('DemoLocal2026!')
                user.save()
            PerfilUsuario.objects.get_or_create(usuario=user, defaults={'rol': role, 'es_demo': True, 'estado_verificacion': 'VERIFICADO'})
            users[role] = user
        vendedor = users['PRODUCTOR']
        Puesto.objects.get_or_create(vendedor=vendedor, defaults={'nombre': 'Mercado demostracion local', 'numero': '12', 'latitud': '-16.398900', 'longitud': '-71.536900'})
        categoria, _ = Categoria.objects.get_or_create(nombre='Productos de demostracion')
        for nombre, precio, foto in [('Tomate demo', '3.00', 'tomate.jpg'), ('Mandarina demo', '2.40', 'mandarina.jpg'), ('Papa demo', '2.00', 'papa_amarilla.jpg')]:
            Producto.objects.get_or_create(productor=vendedor, nombre=nombre, defaults={'categoria': categoria, 'descripcion': 'Producto ficticio para clase.', 'precio': precio, 'stock': 25, 'unidad': 'KG', 'origen': 'Arequipa (demo)', 'imagen_url': '/static/imagenes/'+foto, 'fecha_vencimiento': timezone.now()+timedelta(days=30)})
    if Path(sys.prefix) != Path(sys.base_prefix):
        (Path(sys.prefix)/'mercofertas_instalado').touch()
    print('Demo preparada. Cuentas: vendedor_demo / comprador_demo. Clave: DemoLocal2026!')

if __name__ == '__main__':
    main()
