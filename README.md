# MercOfertas Marketplace Local

## Paquete portable para otra PC

Lee **LEEME_PRIMERO.txt**. En Windows, ejecuta **INICIAR_WINDOWS.cmd**.
El iniciador genera `.env` y una base SQLite nueva con datos ficticios mediante
`preparar_local.py`. Requiere Python >= 3.12 e internet para la primera instalacion.
Las versiones comprobadas estan en `requirements-local.txt`; React viene incluido.
Las instrucciones y cuentas antiguas que aparecen mas abajo corresponden al proyecto
original. Para esta distribucion prevalecen las instrucciones de LEEME_PRIMERO.txt.

Cuentas locales: `vendedor_demo` y `comprador_demo`, clave `DemoLocal2026!`.
No hay credenciales de Google, correo ni pagos reales configuradas. Los pagos
del carrito son simulados para clase. No desplegar esta configuracion en internet.

Esta carpeta es una copia académica independiente. Funciona únicamente en el equipo local y no modifica la web publicada ni su base de datos.

Proyecto universitario desarrollado con **Python y Django** siguiendo una arquitectura **MVT / MVC simple**, base de datos **SQLite** y diseño responsive con **Bootstrap 5**.

La copia incorpora además:

- una interfaz de marketplace desarrollada con **React 18** en `/marketplace-react/`;
- una API JSON con operaciones CRUD en `/api/productos/`;
- búsqueda AJAX en tiempo real con retardo de 250 ms y cancelación de solicitudes anteriores;
- carrito persistente asociado al usuario;
- pasarela de pago simulada para clase, habilitada solo con `DEBUG=True` y `PAGO_DEMO_LOCAL=True`;
- comprobante de pedido y actualización transaccional del stock.

## Estructura del Proyecto

- `mercado/models.py`: Modelos de datos (`PerfilUsuario`, `Categoria`, `Producto`, `Pedido`).
- `mercado/views.py`: Controladores y lógica de negocio para catálogo, pedidos, autenticación y panel de productor.
- `mercado/forms.py`: Formularios con validación de datos y estilos de Bootstrap.
- `mercado/urls.py`: Rutas de navegación entre todas las vistas.
- `templates/`: Plantillas HTML conectadas entre sí con recuadros delimitados (`[Espacio para Imagen]`).

## Cómo ejecutar el proyecto localmente

1. Activar el entorno virtual:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. Instalar dependencias (si es necesario):
   ```powershell
   pip install -r requirements.txt
   ```
3. Copiar `.env.example` a `.env` para el entorno local. Luego aplicar las migraciones:
   ```powershell
   python manage.py migrate
   ```
4. Iniciar el servidor de desarrollo:
   ```powershell
   python manage.py runserver
   ```
5. Abrir en el navegador: `http://127.0.0.1:8000/`

La configuración `.env` incluida ya habilita los datos y el pago de demostración. Ningún pago de la copia local cobra dinero real.

## API académica

- `GET /api/productos/?q=texto`: lista y busca productos.
- `POST /api/productos/`: crea un producto para el vendedor autenticado.
- `GET /api/productos/<id>/`: obtiene un producto.
- `PUT` o `PATCH /api/productos/<id>/`: actualiza un producto propio.
- `DELETE /api/productos/<id>/`: elimina un producto propio.

Las operaciones de escritura requieren sesión, propiedad del producto, token CSRF y datos JSON válidos. Los errores se devuelven en JSON con códigos HTTP 400, 401, 403 o 404.

## Cuentas de prueba

Para una demo local, configura `DEBUG=True` y `DATOS_DEMO_AUTOMATICOS=True`.
Las cuentas se crean al abrir el inicio cuando la base aún no tiene productos.

- **Productor Agrícola:**
  - Usuario: `productor_mantaro`
  - Contraseña: `agro12345`
- **Comprador:**
  - Usuario: `comprador_lima`
  - Contraseña: `agro12345`

## Despliegue

- Configura `DEBUG=False`, una `SECRET_KEY` aleatoria de al menos 50 caracteres y los dominios reales en `ALLOWED_HOSTS`. Puedes generar la clave con `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
- Sirve por HTTPS. Si un proxy termina TLS, activa `TRUST_PROXY_HTTPS=True` solo si ese proxy reemplaza `X-Forwarded-Proto` y Django recibe tráfico únicamente desde él.
- Ejecuta `python manage.py migrate`, `python manage.py collectstatic` y `python manage.py check --deploy`. Sirve `staticfiles/` y las fotos públicas de `media/` desde el servidor web. Mantén `privado/` fuera de sus rutas públicas.
- El acceso con Google usa el identificador de la cuenta de Google. Las cuentas creadas con el flujo antiguo requieren asistencia para volver a vincularlas después de verificar su titularidad.
- La web publica productos para compras presenciales. La lista del comprador no reserva stock ni genera pedidos. El vendedor actualiza la cantidad restante desde su panel y el catálogo la consulta cada 5 segundos. Los comprobantes antiguos se conservan como historial.

Configura GOOGLE_MAPS_API_KEY con Maps JavaScript API habilitada y restringida a los dominios de la web para seleccionar el puesto directamente en el mapa. Sin esa clave se pueden pegar coordenadas de Google Maps. El enlace Cómo llegar abre Google Maps con la ubicación guardada.

## Seguridad

- Tras 5 contraseñas equivocadas, la cuenta espera 15 minutos (`LOGIN_INTENTOS_MAXIMOS` y `LOGIN_MINUTOS_BLOQUEO` en `.env`).
- Cada correo solo puede usarse en una cuenta.
- Las fotos se revisan por su contenido y se guardan con un nombre al azar.
- Puedes cambiar la ruta del panel de administración con `ADMIN_URL=otra-ruta/` en `.env`.
- Cuentas antiguas que no pueden entrar con Google ("ya tienes una cuenta con ese correo"): si tienen contraseña, entran con ella y usan **Vincular con Google** en Mi perfil. Si no tienen contraseña, el administrador genera un enlace de 1 hora con `python manage.py enlace_google correo@gmail.com` y se lo pasa a la persona.
