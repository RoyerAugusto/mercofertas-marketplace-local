from pathlib import Path
from datetime import date

from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'entregables'
IMG = ROOT / 'evidencias'
OUT.mkdir(exist_ok=True)


def crop(source, target, box):
    with Image.open(source) as image:
        image.crop(box).save(target, optimize=True)


crop(IMG / '01_inicio.png', IMG / 'informe_inicio.png', (0, 0, 1440, 1450))
crop(IMG / '05_responsive_movil.png', IMG / 'informe_movil.png', (0, 0, 390, 1050))


doc = Document()
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(.72)
section.bottom_margin = Inches(.72)
section.left_margin = Inches(.78)
section.right_margin = Inches(.78)


styles = doc.styles
styles['Normal'].font.name = 'Aptos'
styles['Normal']._element.rPr.rFonts.set(qn('w:ascii'), 'Aptos')
styles['Normal']._element.rPr.rFonts.set(qn('w:hAnsi'), 'Aptos')
styles['Normal'].font.size = Pt(10.5)
styles['Normal'].paragraph_format.space_after = Pt(6)
styles['Normal'].paragraph_format.line_spacing = 1.08
for name, size in [('Title', 25), ('Heading 1', 17), ('Heading 2', 13), ('Heading 3', 11)]:
    style = styles[name]
    style.font.name = 'Aptos Display'
    style._element.rPr.rFonts.set(qn('w:ascii'), 'Aptos Display')
    style._element.rPr.rFonts.set(qn('w:hAnsi'), 'Aptos Display')
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.font.bold = True
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.space_before = Pt(10)
    style.paragraph_format.space_after = Pt(6)

# Word aplica a veces una línea azul al estilo Title. Se elimina para conservar una portada limpia.
title_ppr = styles['Title']._element.get_or_add_pPr()
title_border = title_ppr.find(qn('w:pBdr'))
if title_border is not None:
    title_ppr.remove(title_border)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tc_pr.append(shd)
    shd.set(qn('w:fill'), fill)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in('w:tcMar')
    if tc_mar is None:
        tc_mar = OxmlElement('w:tcMar')
        tc_pr.append(tc_mar)
    for margin, value in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tc_mar.find(qn(f'w:{margin}'))
        if node is None:
            node = OxmlElement(f'w:{margin}')
            tc_mar.append(node)
        node.set(qn('w:w'), str(value))
        node.set(qn('w:type'), 'dxa')


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    tr_pr.append(tbl_header)


def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = 'Table Grid'
    hdr = t.rows[0]
    set_repeat_table_header(hdr)
    for index, text in enumerate(headers):
        cell = hdr.cells[index]
        shade(cell, '1F4E3D')
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(text))
        run.bold = True
        run.font.color.rgb = RGBColor(255, 255, 255)
        run.font.size = Pt(9.2)
        set_cell_margins(cell)
        if widths:
            cell.width = Inches(widths[index])
    for row_index, values in enumerate(rows):
        row = t.add_row()
        cant_split = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(cant_split)
        cells = row.cells
        for index, value in enumerate(values):
            cell = cells[index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if row_index % 2:
                shade(cell, 'F2F7F3')
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(value))
            run.font.size = Pt(9.1)
            set_cell_margins(cell)
            if widths:
                cell.width = Inches(widths[index])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet' if level == 0 else 'List Bullet 2')
    p.add_run(text)
    return p


number_counter = 0


def reset_numbering():
    global number_counter
    number_counter = 0


def number(text):
    global number_counter
    number_counter += 1
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(.25)
    p.paragraph_format.first_line_indent = Inches(-.25)
    p.add_run(f'{number_counter}.  ').bold = True
    p.add_run(text)
    return p


def code_block(text):
    for line in text.strip().splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(.25)
        p.paragraph_format.right_indent = Inches(.25)
        p.paragraph_format.space_after = Pt(0)
        shade_paragraph = OxmlElement('w:shd')
        shade_paragraph.set(qn('w:fill'), 'F3F3F3')
        p._p.get_or_add_pPr().append(shade_paragraph)
        run = p.add_run(line)
        run.font.name = 'Consolas'
        run._element.rPr.rFonts.set(qn('w:ascii'), 'Consolas')
        run._element.rPr.rFonts.set(qn('w:hAnsi'), 'Consolas')
        run.font.size = Pt(8.5)


def figure(path, caption, width=6.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(8)
    c.paragraph_format.keep_with_next = False
    run = c.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)


def page_break():
    doc.add_page_break()


# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(28)
p.add_run().add_picture(str(ROOT / 'static' / 'imagenes' / 'logo-mercofertas.png'), width=Inches(1.35))

title = doc.add_paragraph(style='Title')
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.space_before = Pt(20)
title.add_run('Informe del proyecto final MercOfertas Marketplace Local')

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.paragraph_format.space_before = Pt(8)
run = subtitle.add_run('Aplicación empresarial con Django React API CRUD carrito y pago de demostración')
run.bold = True
run.font.size = Pt(14)

doc.add_paragraph()
meta = table(['Dato', 'Información'], [
    ('Autor', 'Royer Quilla'),
    ('Curso', 'Aplicaciones Empresariales'),
    ('Tipo de entrega', 'Copia académica ejecutada únicamente en local'),
    ('Fecha', '29 de noviembre de 2026'),
], widths=[1.8, 4.6])
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run('La copia local se creó sin modificar el proyecto publicado ni su base de datos.').italic = True
page_break()


doc.add_heading('Resumen ejecutivo', level=1)
doc.add_paragraph(
    'MercOfertas Marketplace Local es una copia académica del proyecto MercOfertas preparada para demostrar los conocimientos solicitados en el curso de Aplicaciones Empresariales. La solución usa Django como servidor y capa de negocio, SQLite como base de datos, React para una interfaz interactiva de catálogo y una API JSON propia para consultar y administrar productos. También incluye autenticación, carrito persistente, stock dinámico, diseño responsivo y una pasarela de pago simulada que funciona solo en el entorno local.'
)
doc.add_paragraph(
    'La implementación cumple los cuatro componentes principales de la rúbrica. La API permite operaciones CRUD con validación, manejo de errores y control de propiedad; el buscador React consulta datos mediante AJAX sin recargar; la interfaz se adapta a computadora y teléfono; y el flujo de pago registra pedidos, valida existencias y reduce el stock dentro de una transacción. El pago está marcado como simulación y no recibe datos bancarios ni realiza cobros.'
)

doc.add_heading('Contenido', level=1)
for item in [
    '1 Descripción del problema y objetivos',
    '2 Alcance de la copia académica',
    '3 Arquitectura y tecnologías',
    '4 Base de datos y modelos',
    '5 API CRUD y manejo de errores',
    '6 React y buscador AJAX',
    '7 Carrito y pasarela de pago',
    '8 Diseño responsivo',
    '9 Seguridad',
    '10 Pruebas y evidencias',
    '11 Instalación y demostración',
    '12 Correspondencia con la rúbrica',
    '13 Conclusiones y referencias',
]:
    bullet(item)


doc.add_heading('Descripción del problema y objetivos', level=1)
doc.add_paragraph(
    'Los comerciantes de los mercados de Arequipa necesitan mostrar productos, precios, stock y ofertas antes de que el comprador visite el puesto. MercOfertas centraliza esa información, permite comparar alternativas y ayuda a organizar una lista de compra. En el proyecto también se registra la frescura declarada por el vendedor, lo que favorece la venta oportuna de alimentos todavía aptos y reduce pérdidas.'
)
doc.add_heading('Objetivo general', level=2)
doc.add_paragraph(
    'Desarrollar y documentar un marketplace local con Django y React que conecte vendedores y compradores, administre productos mediante una API, mantenga un carrito por usuario y demuestre un proceso de pago controlado.'
)
doc.add_heading('Objetivos específicos', level=2)
for text in [
    'Implementar una API JSON con creación, consulta, actualización y eliminación de productos.',
    'Integrar React para buscar y presentar resultados dinámicos sin recargar la página.',
    'Conservar el carrito y los pedidos en una base de datos relacional.',
    'Simular una pasarela de pago sin utilizar dinero ni credenciales financieras reales.',
    'Mantener una interfaz usable en computadora, tableta y teléfono.',
    'Aplicar autenticación, CSRF, validaciones, permisos y pruebas automatizadas.',
]:
    bullet(text)


doc.add_heading('Alcance de la copia académica', level=1)
doc.add_paragraph(
    'El trabajo se realizó sobre una copia independiente denominada mercofertas_marketplace_local. La carpeta no contiene la conexión Git del proyecto publicado y usa su propia base SQLite. Por ello, los cambios, usuarios, pedidos y productos de la demostración permanecen en el equipo local.'
)
table(['Incluido', 'Tratamiento en la copia'], [
    ('Catálogo y ofertas', 'Se conservan las funciones del proyecto base y se cargan productos de demostración.'),
    ('React', 'Se añade una página específica con búsqueda, renderizado y acciones interactivas.'),
    ('API', 'Se exponen endpoints JSON para CRUD de productos.'),
    ('Carrito', 'Se guarda por usuario mediante ItemCarrito.'),
    ('Pago', 'Se simula una aprobación local y se crea un Pedido con estado SIMULADO.'),
    ('Servicios externos', 'Se documentan, pero la demostración no requiere claves reales.'),
    ('Producción', 'No se despliega ni se conecta a la base de datos de la web pública.'),
], widths=[1.6, 4.8])


doc.add_heading('Arquitectura y tecnologías', level=1)
doc.add_paragraph(
    'La aplicación sigue el patrón MVT de Django. El navegador solicita páginas o datos; Django valida la petición y ejecuta la lógica; los modelos consultan SQLite; y la respuesta se entrega como HTML o JSON. React funciona como una isla interactiva dentro de una plantilla Django y consume la API con fetch.'
)
table(['Capa', 'Tecnología', 'Responsabilidad'], [
    ('Presentación', 'HTML5 Bootstrap 5 CSS', 'Estructura visual, componentes y diseño responsivo.'),
    ('Interfaz dinámica', 'React 18.3.1', 'Estado del buscador, resultados, creación y eliminación visibles.'),
    ('Comunicación', 'Fetch AJAX y JSON', 'Peticiones asíncronas sin recargar la página.'),
    ('Servidor', 'Django 6.1.3', 'Rutas, autenticación, validaciones, permisos y reglas de negocio.'),
    ('Persistencia', 'SQLite', 'Usuarios, perfiles, puestos, productos, carrito, pedidos y pagos.'),
    ('Pruebas', 'Django TestCase', 'Pruebas unitarias y de integración con base temporal.'),
], widths=[1.35, 1.7, 3.35])

doc.add_heading('Flujo de una búsqueda', level=2)
reset_numbering()
for text in [
    'El usuario escribe en el buscador React.',
    'React espera 250 milisegundos para evitar solicitudes innecesarias y cancela la consulta anterior con AbortController.',
    'El navegador envía GET /api/productos/?q=texto.',
    'Django filtra nombre, descripción, categoría y mercado con consultas icontains.',
    'La API devuelve JSON y React actualiza las tarjetas sin recargar la página.',
]:
    number(text)

figure(IMG / 'informe_inicio.png', 'Figura 1  Página principal de la copia local con ofertas y productos de demostración', 6.55)


doc.add_heading('Base de datos y modelos', level=1)
doc.add_paragraph(
    'SQLite se utiliza porque permite ejecutar el proyecto en cualquier equipo sin instalar un servidor adicional. Django crea y actualiza las tablas mediante migraciones. Las relaciones se expresan con claves foráneas y restricciones de unicidad.'
)
table(['Modelo', 'Función principal', 'Relaciones relevantes'], [
    ('User y PerfilUsuario', 'Identidad, rol y datos de comprador o vendedor.', 'Un perfil por usuario.'),
    ('Puesto', 'Mercado, número, dirección, coordenadas y medios de pago.', 'Un puesto principal por vendedor.'),
    ('Categoria', 'Clasificación de productos.', 'Una categoría agrupa muchos productos.'),
    ('Producto', 'Precio, stock, frescura, oferta, imagen y disponibilidad.', 'Pertenece a un vendedor y una categoría.'),
    ('ItemCarrito', 'Producto y cantidad elegida por el comprador.', 'Pertenece a usuario y producto.'),
    ('Pedido', 'Resultado del checkout, total, estado y código de transacción.', 'Pertenece a comprador y producto.'),
    ('PagoComision', 'Pago para destacar una oferta en el proyecto base.', 'Pertenece a producto y vendedor.'),
], widths=[1.5, 2.75, 2.15])

doc.add_heading('Operaciones de datos', level=2)
doc.add_paragraph(
    'La API utiliza el ORM de Django. Las altas se realizan con Producto.objects.create, las consultas con filtros y select_related, las actualizaciones asignan solo campos validados y las eliminaciones verifican primero que el usuario sea propietario. El checkout usa transaction.atomic y select_for_update para impedir que dos compras consuman el mismo stock simultáneamente.'
)


doc.add_heading('API CRUD y manejo de errores', level=1)
doc.add_paragraph(
    'La API se implementó sin una dependencia adicional. Devuelve JsonResponse y usa códigos HTTP para que React pueda diferenciar un resultado correcto de un error de validación, autenticación o permisos.'
)
table(['Método y ruta', 'Operación', 'Acceso'], [
    ('GET /api/productos/?q=texto', 'Listar y buscar productos publicados.', 'Público'),
    ('POST /api/productos/', 'Crear un producto.', 'Vendedor autenticado con puesto'),
    ('GET /api/productos/id/', 'Consultar el detalle JSON.', 'Público si está publicado'),
    ('PUT o PATCH /api/productos/id/', 'Actualizar todos o algunos campos.', 'Propietario'),
    ('DELETE /api/productos/id/', 'Eliminar el producto.', 'Propietario'),
], widths=[2.4, 2.65, 1.35])

doc.add_heading('Validaciones y respuestas', level=2)
table(['Código', 'Caso controlado'], [
    ('200', 'Consulta o actualización correcta.'),
    ('201', 'Producto creado correctamente.'),
    ('204', 'Producto eliminado sin contenido de respuesta.'),
    ('400', 'JSON incorrecto, precio negativo, categoría inválida o stock fuera de rango.'),
    ('401', 'El usuario no inició sesión.'),
    ('403', 'El usuario no es vendedor o intenta modificar un producto ajeno.'),
    ('404', 'El producto no existe o no puede mostrarse.'),
], widths=[1.1, 5.3])

code_block("GET /api/productos/?q=tomate\n\n{\n  \"productos\": [{\"id\": 1, \"nombre\": \"Tomate italiano\", \"precio\": \"3.00\", \"stock\": 35}],\n  \"total\": 1\n}")


doc.add_heading('React y buscador AJAX', level=1)
doc.add_paragraph(
    'React 18.3.1 se guarda dentro de static/vendor para que la demostración pueda ejecutarse sin depender de una conexión a Internet. El componente mantiene los estados de texto, productos, categorías, carga, errores y mensajes. Cada cambio de búsqueda ejecuta fetch después de 250 milisegundos y reemplaza el listado en pantalla.'
)
doc.add_paragraph(
    'La misma interfaz permite al vendedor crear productos mediante POST y eliminar productos propios mediante DELETE. Las peticiones de escritura incluyen el token CSRF. Si la API devuelve un error, React muestra el mensaje sin abandonar la página.'
)
figure(IMG / '02_react_ajax.png', 'Figura 2  Búsqueda AJAX de tomate realizada por el componente React', 5.35)


doc.add_heading('Carrito y pasarela de pago', level=1)
doc.add_heading('Carrito persistente', level=2)
doc.add_paragraph(
    'Cada elemento del carrito se guarda en ItemCarrito y queda asociado al usuario autenticado. El servidor calcula el subtotal con la cantidad y el precio vigente. El endpoint de stock permite refrescar disponibilidad mientras el comprador revisa su lista.'
)
figure(IMG / '03_carrito.png', 'Figura 3  Carrito asociado al comprador con stock y total calculados', 6.55)

doc.add_heading('Pago académico controlado', level=2)
doc.add_paragraph(
    'La pasarela de clase se habilita únicamente cuando DEBUG y PAGO_DEMO_LOCAL están activos. La pantalla no solicita número de tarjeta, CVV, contraseña ni datos reales. Al confirmar, el servidor vuelve a validar el stock, crea los pedidos, asigna un código DEMO, marca el pago como SIMULADO, descuenta existencias y vacía el carrito dentro de una transacción.'
)
doc.add_paragraph(
    'El proyecto base también conserva una integración de Mercado Pago para la publicidad de ofertas. Esa integración crea preferencias y verifica notificaciones con la API. Para la exposición local no se configura un access token porque el objetivo es demostrar la arquitectura sin provocar cobros.'
)
figure(IMG / '04_pago_demo.png', 'Figura 4  Pasarela local claramente identificada como simulación sin cobro', 6.55)


doc.add_heading('Diseño responsivo', level=1)
doc.add_paragraph(
    'La interfaz combina la cuadrícula de Bootstrap con reglas CSS propias. El marketplace presenta cuatro columnas en escritorio, dos en tableta y una en teléfono. La navegación cambia a una barra inferior móvil y los botones mantienen un área táctil amplia.'
)
table(['Ancho aproximado', 'Comportamiento'], [
    ('Más de 992 px', 'Cuatro tarjetas por fila y navegación completa.'),
    ('Entre 576 y 992 px', 'Dos tarjetas por fila.'),
    ('Menos de 576 px', 'Una tarjeta por fila, buscador apilado y navegación móvil.'),
], widths=[1.7, 4.7])
figure(IMG / 'informe_movil.png', 'Figura 5  Marketplace React en una pantalla móvil de 390 píxeles', 2.25)


doc.add_heading('Seguridad', level=1)
doc.add_paragraph(
    'La seguridad se aplica tanto a las páginas Django como a la API. La copia mantiene las protecciones del proyecto base y añade controles específicos para las operaciones JSON.'
)
for text in [
    'Autenticación obligatoria para crear, actualizar o eliminar productos.',
    'Autorización por propiedad para impedir cambios sobre productos de otros vendedores.',
    'Protección CSRF en formularios y solicitudes fetch de escritura.',
    'Validación de nombre, categoría, precio y stock antes de guardar.',
    'Consultas parametrizadas mediante el ORM de Django.',
    'Transacciones atómicas y bloqueo de productos durante el pago.',
    'Contraseñas almacenadas con hash y límites de intentos en el proyecto base.',
    'Configuraciones de producción para HTTPS, cookies seguras y encabezados de seguridad.',
    'Pasarela simulada desactivada automáticamente cuando DEBUG es falso.',
]:
    bullet(text)

doc.add_heading('APIs y servicios utilizados', level=2)
table(['API o servicio', 'Uso en el proyecto', 'Uso en la demostración local'], [
    ('API JSON propia', 'Productos, búsqueda y CRUD.', 'Activa'),
    ('Endpoint de stock', 'Consulta disponibilidad y precio.', 'Activo'),
    ('Mercado Pago', 'Publicidad de ofertas y confirmación por API.', 'Sin credenciales reales'),
    ('Google Maps', 'Ubicación del puesto y rutas.', 'Opcional'),
    ('Google OAuth', 'Inicio de sesión con Google.', 'Opcional'),
    ('Gmail SMTP', 'Envío de correos y comprobantes.', 'Usa consola si no hay credenciales'),
], widths=[1.55, 2.65, 2.2])


doc.add_heading('Pruebas y evidencias', level=1)
doc.add_paragraph(
    'Se ejecutó la suite completa con una base de datos temporal. El resultado fue 148 pruebas aprobadas y cero fallos. Tres pruebas nuevas cubren la ampliación académica.'
)
table(['Prueba nueva', 'Verificación'], [
    ('Búsqueda dinámica', 'La consulta tomate devuelve el producto y quinua devuelve cero resultados.'),
    ('CRUD y permisos', 'Crea, consulta, actualiza, rechaza datos inválidos, protege la propiedad y elimina.'),
    ('Pago simulado', 'Crea Pedido, registra SIMULADO, reduce stock y vacía el carrito.'),
], widths=[1.8, 4.6])
doc.add_heading('Comandos de verificación', level=2)
code_block("python manage.py check\npython manage.py migrate\npython manage.py test\n\nResultado: Ran 148 tests\nOK")


doc.add_heading('Instalación y demostración', level=1)
doc.add_heading('Requisitos', level=2)
for text in ['Python 3.12 o superior', 'Navegador moderno', 'Windows PowerShell o una terminal equivalente']:
    bullet(text)

doc.add_heading('Ejecución local', level=2)
reset_numbering()
for text in [
    'Abrir una terminal en la carpeta mercofertas_marketplace_local.',
    'Activar el entorno con .\\.venv\\Scripts\\Activate.ps1.',
    'Ejecutar python manage.py migrate.',
    'Ejecutar python manage.py demo_academico para crear datos de clase.',
    'Ejecutar python manage.py runserver.',
    'Abrir http://127.0.0.1:8000/.',
]:
    number(text)

doc.add_heading('Cuentas de demostración', level=2)
table(['Rol', 'Usuario', 'Contraseña'], [
    ('Vendedor', 'vendedor_demo', 'DemoMercado2026'),
    ('Comprador', 'comprador_demo', 'DemoMercado2026'),
], widths=[1.5, 2.25, 2.65])

doc.add_heading('Guion breve para la exposición', level=2)
reset_numbering()
for text in [
    'Abrir la página principal y explicar que Django obtiene los productos desde SQLite.',
    'Entrar en Marketplace React y escribir tomate para demostrar AJAX sin recarga.',
    'Iniciar sesión como vendedor y crear un producto desde el formulario React.',
    'Iniciar sesión como comprador, agregar un producto y abrir el carrito.',
    'Entrar en la pasarela de prueba, explicar las validaciones y simular la aprobación.',
    'Mostrar el comprobante, el pedido creado y la reducción del stock.',
    'Cambiar el ancho del navegador para demostrar el diseño responsivo.',
]:
    number(text)


doc.add_heading('Correspondencia con la rúbrica', level=1)
table(['Criterio', 'Evidencia implementada', 'Cómo demostrarlo'], [
    ('Conexión a base de datos o API', 'SQLite, ORM Django y API CRUD JSON con validaciones, errores y permisos.', 'Crear, consultar, editar y eliminar un producto; mostrar los códigos HTTP.'),
    ('Diseño responsivo', 'Bootstrap 5 y cuadrícula React de cuatro, dos y una columna.', 'Cambiar de escritorio a vista móvil.'),
    ('Buscador con AJAX', 'React fetch, espera de 250 ms, AbortController y actualización sin recarga.', 'Escribir tomate y observar un resultado inmediato.'),
    ('Pasarela de pagos', 'Checkout local, transacción atómica, código DEMO, Pedido SIMULADO y descuento de stock.', 'Agregar al carrito y simular la aprobación.'),
], widths=[1.6, 3.15, 1.85])
doc.add_paragraph(
    'La evidencia permite evaluar cada criterio de forma directa. La calificación final corresponde al docente y depende también de la exposición y de las reglas específicas del curso.'
)


doc.add_heading('Conclusiones', level=1)
doc.add_paragraph(
    'La copia académica demuestra la integración entre Django y React sin modificar el sistema publicado. Django concentra la seguridad, las reglas de negocio y la persistencia; React mejora la interacción del catálogo; y la API desacopla la consulta de productos de la presentación.'
)
doc.add_paragraph(
    'El carrito y el pago simulado permiten explicar un flujo completo de marketplace. La transacción del checkout evita inconsistencias de stock y el estado SIMULADO deja claro que no existe un cobro real. Las 148 pruebas aprobadas aportan evidencia de funcionamiento y reducen el riesgo de errores durante la exposición.'
)

doc.add_heading('Referencias técnicas', level=1)
for text in [
    'Django Software Foundation. Documentación de Django. https://docs.djangoproject.com/',
    'React. Documentación oficial. https://react.dev/',
    'MDN Web Docs. Fetch API. https://developer.mozilla.org/docs/Web/API/Fetch_API',
    'Bootstrap. Documentación oficial. https://getbootstrap.com/docs/',
    'Mercado Pago Developers. Documentación de Checkout. https://www.mercadopago.com.pe/developers/',
]:
    bullet(text)

doc.add_heading('Anexo de archivos principales', level=1)
table(['Archivo', 'Responsabilidad'], [
    ('mercado/api.py', 'API CRUD, serialización, búsqueda y validaciones.'),
    ('mercado/checkout_demo.py', 'Pago simulado y creación transaccional de pedidos.'),
    ('static/js/marketplace-react.js', 'Componente React, estado, AJAX y acciones.'),
    ('static/css/marketplace-react.css', 'Cuadrícula y adaptación responsiva.'),
    ('templates/marketplace_react.html', 'Contenedor y carga local de React.'),
    ('templates/checkout_demo.html', 'Pantalla académica de pago.'),
    ('mercado/test_marketplace_academico.py', 'Pruebas nuevas de API y checkout.'),
    ('mercado/management/commands/demo_academico.py', 'Datos y cuentas de demostración.'),
], widths=[2.8, 3.6])


# Footer with page number field
for sec in doc.sections:
    footer = sec.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('MercOfertas Marketplace Local   ')
    run.font.size = Pt(8)
    fld_char1 = OxmlElement('w:fldChar')
    fld_char1.set(qn('w:fldCharType'), 'begin')
    instr_text = OxmlElement('w:instrText')
    instr_text.set(qn('xml:space'), 'preserve')
    instr_text.text = 'PAGE'
    fld_char2 = OxmlElement('w:fldChar')
    fld_char2.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


path = OUT / 'Informe_Proyecto_Final_MercOfertas.docx'
doc.core_properties.title = 'Informe del proyecto final MercOfertas Marketplace Local'
doc.core_properties.author = 'Royer Quilla'
doc.core_properties.subject = 'Aplicaciones Empresariales'
doc.save(path)
print(path)
