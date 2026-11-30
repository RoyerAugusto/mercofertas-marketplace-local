(function () {
    'use strict';
    var root = document.getElementById('marketplace-react');
    if (!root || !window.React || !window.ReactDOM) return;
    var h = React.createElement;
    var apiUrl = root.dataset.apiUrl;
    var authenticated = root.dataset.authenticated === 'true';
    var canManage = root.dataset.canManage === 'true';

    function csrfToken() {
        var match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : '';
    }

    function App() {
        var _search = React.useState(''), search = _search[0], setSearch = _search[1];
        var _items = React.useState([]), items = _items[0], setItems = _items[1];
        var _cats = React.useState([]), cats = _cats[0], setCats = _cats[1];
        var _loading = React.useState(true), loading = _loading[0], setLoading = _loading[1];
        var _error = React.useState(''), error = _error[0], setError = _error[1];
        var _notice = React.useState(''), notice = _notice[0], setNotice = _notice[1];
        var _form = React.useState({nombre: '', descripcion: '', precio: '', stock: 1, categoria_id: ''});
        var form = _form[0], setForm = _form[1];

        React.useEffect(function () {
            var controller = new AbortController();
            var timer = window.setTimeout(function () {
                setLoading(true); setError('');
                fetch(apiUrl + '?q=' + encodeURIComponent(search), {signal: controller.signal})
                    .then(function (r) { if (!r.ok) throw new Error('No se pudo consultar la API.'); return r.json(); })
                    .then(function (data) {
                        setItems(data.productos || []); setCats(data.categorias || []);
                        if (!form.categoria_id && data.categorias && data.categorias[0]) {
                            setForm(Object.assign({}, form, {categoria_id: String(data.categorias[0].id)}));
                        }
                    })
                    .catch(function (e) { if (e.name !== 'AbortError') setError(e.message); })
                    .finally(function () { setLoading(false); });
            }, 250);
            return function () { window.clearTimeout(timer); controller.abort(); };
        }, [search]);

        function crearProducto(event) {
            event.preventDefault(); setError(''); setNotice('');
            fetch(apiUrl, {
                method: 'POST',
                headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken()},
                body: JSON.stringify(form)
            }).then(function (r) { return r.json().then(function (d) { return {ok: r.ok, data: d}; }); })
              .then(function (result) {
                  if (!result.ok) throw new Error(result.data.error || 'No se pudo publicar.');
                  setItems([result.data.producto].concat(items));
                  setForm(Object.assign({}, form, {nombre: '', descripcion: '', precio: '', stock: 1}));
                  setNotice('Producto creado mediante la API CRUD.');
              }).catch(function (e) { setError(e.message); });
        }

        function eliminarProducto(producto) {
            if (!window.confirm('¿Eliminar ' + producto.nombre + '?')) return;
            fetch(apiUrl + producto.id + '/', {method: 'DELETE', headers: {'X-CSRFToken': csrfToken()}})
                .then(function (r) { if (!r.ok && r.status !== 204) throw new Error('No se pudo eliminar.'); setItems(items.filter(function (x) { return x.id !== producto.id; })); })
                .catch(function (e) { setError(e.message); });
        }

        function agregar(producto) {
            if (!authenticated) { window.location.href = root.dataset.loginUrl; return; }
            var url = root.dataset.cartTemplate.replace('/0/', '/' + producto.id + '/');
            var body = new URLSearchParams({cantidad: '1'});
            fetch(url, {method: 'POST', headers: {'X-CSRFToken': csrfToken(), 'X-Carrito-Rapido': '1'}, body: body})
                .then(function (r) { if (!r.ok) throw new Error('No se pudo agregar al carrito.'); return r.json(); })
                .then(function (data) {
                    var counter = document.getElementById('contadorCarrito');
                    if (counter) { counter.textContent = data.total_carrito; counter.classList.remove('d-none'); }
                    setNotice(producto.nombre + ' se agregó al carrito.');
                }).catch(function (e) { setError(e.message); });
        }

        var formNode = canManage ? h('form', {className: 'react-formulario', onSubmit: crearProducto},
            h('h2', {className: 'h5 fw-bold'}, 'Publicar con la API'),
            h('div', {className: 'row g-2'},
                h('div', {className: 'col-md-3'}, h('input', {className: 'form-control', required: true, placeholder: 'Producto', value: form.nombre, onChange: function (e) { setForm(Object.assign({}, form, {nombre: e.target.value})); }})),
                h('div', {className: 'col-md-2'}, h('input', {className: 'form-control', required: true, type: 'number', min: '.01', step: '.01', placeholder: 'Precio', value: form.precio, onChange: function (e) { setForm(Object.assign({}, form, {precio: e.target.value})); }})),
                h('div', {className: 'col-md-2'}, h('input', {className: 'form-control', required: true, type: 'number', min: '0', placeholder: 'Stock', value: form.stock, onChange: function (e) { setForm(Object.assign({}, form, {stock: e.target.value})); }})),
                h('div', {className: 'col-md-3'}, h('select', {className: 'form-select', required: true, value: form.categoria_id, onChange: function (e) { setForm(Object.assign({}, form, {categoria_id: e.target.value})); }}, cats.map(function (c) { return h('option', {key: c.id, value: c.id}, c.nombre); }))),
                h('div', {className: 'col-md-2 d-grid'}, h('button', {className: 'btn btn-success'}, 'Publicar'))
            ),
            h('textarea', {className: 'form-control mt-2', rows: 2, placeholder: 'Descripción', value: form.descripcion, onChange: function (e) { setForm(Object.assign({}, form, {descripcion: e.target.value})); }})
        ) : null;

        return h(React.Fragment, null,
            formNode,
            h('div', {className: 'react-toolbar'},
                h('div', {className: 'buscador d-flex'}, h('i', {className: 'bi bi-search', 'aria-hidden': 'true'}), h('input', {type: 'search', value: search, onChange: function (e) { setSearch(e.target.value); }, placeholder: 'Busca producto, categoría o mercado...', 'aria-label': 'Buscar productos con AJAX'})),
                h('span', {className: 'badge text-bg-light align-self-center p-2'}, items.length + ' resultado' + (items.length === 1 ? '' : 's'))
            ),
            notice ? h('div', {className: 'alert alert-success', role: 'status'}, notice) : null,
            error ? h('div', {className: 'alert alert-danger', role: 'alert'}, error) : null,
            loading ? h('div', {className: 'react-estado'}, h('div', {className: 'spinner-border text-success', role: 'status'})) :
            items.length ? h('div', {className: 'react-grid'}, items.map(function (p) {
                return h('article', {className: 'react-card', key: p.id},
                    h('img', {src: p.imagen, alt: '', loading: 'lazy', onError: function (e) { e.currentTarget.src = '/static/imagenes/finca_productor.jpg'; }}),
                    h('div', {className: 'react-card-body'},
                        h('div', {className: 'small text-muted'}, p.categoria + ' · ' + p.mercado),
                        h('h2', {className: 'h5 fw-bold mt-1'}, p.nombre),
                        h('p', {className: 'small text-muted flex-grow-1'}, p.descripcion || 'Producto disponible en el mercado.'),
                        h('div', {className: 'd-flex justify-content-between align-items-center mb-3'}, h('span', {className: 'precio'}, 'S/ ' + p.precio), h('span', {className: 'small'}, 'Stock: ' + p.stock)),
                        h('div', {className: 'd-flex gap-2'},
                            h('a', {className: 'btn btn-outline-success flex-grow-1', href: p.detalle_url}, 'Ver'),
                            h('button', {className: 'btn btn-success flex-grow-1', type: 'button', onClick: function () { agregar(p); }}, 'Agregar'),
                            p.es_mio ? h('button', {className: 'btn btn-outline-danger', type: 'button', title: 'Eliminar', onClick: function () { eliminarProducto(p); }}, h('i', {className: 'bi bi-trash3'})) : null
                        )
                    )
                );
            })) : h('div', {className: 'react-estado'}, h('div', null, h('i', {className: 'bi bi-search fs-1 text-muted'}), h('p', {className: 'mt-2 text-muted'}, 'No encontramos productos con esa búsqueda.')))
        );
    }

    ReactDOM.createRoot(root).render(h(App));
}());
