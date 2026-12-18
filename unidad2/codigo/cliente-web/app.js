// Cliente web independiente para el sistema de Préstamo de Equipos.
// Se carga con <script src="app.js" defer></script>: JS clásico, sin módulos ES.

const API = 'http://localhost:8000/api/v1';

// ---------- Utilidades ----------

function escapeHtml(texto) {
  const div = document.createElement('div');
  div.textContent = String(texto == null ? '' : texto);
  return div.innerHTML;
}

// Crea un Error con las propiedades que el manejo de errores del cliente necesita.
function nuevoError(status, codigo, mensaje, detalles) {
  const err = new Error(mensaje);
  err.status = status;
  err.codigo = codigo;
  err.detalles = detalles;
  err.mensaje = mensaje;
  err.error = { status: err.status, codigo: err.codigo, mensaje: err.mensaje, detalles: err.detalles };
  return err;
}

// Función centralizada: hace fetch(API + endpoint, opciones), comprueba
// response.ok, lee JSON (salvo 204) y propaga los datos del error.
async function solicitar(endpoint, opciones = {}) {
  const respuesta = await fetch(API + endpoint, opciones);
  if (!respuesta.ok) {
    let datos = null;
    try {
      datos = await respuesta.json();
    } catch (e) {
      datos = null;
    }
    if (datos && datos.error) {
      throw nuevoError(respuesta.status, datos.error.codigo, datos.error.mensaje, datos.error.detalles);
    }
    throw nuevoError(respuesta.status, null, 'La respuesta no contiene un cuerpo JSON válido', null);
  }
  if (respuesta.status === 204) {
    return null;
  }
  return respuesta.json();
}

// ---------- Estados visuales (contenedor #estado) ----------

function mostrarEstado(tipo, texto) {
  const contenedor = document.getElementById('estado');
  let html;
  if (tipo === 'Cargando') {
    html = '<div class="alert alert-secondary d-flex align-items-center gap-2" role="status">' +
      '<div class="spinner-border spinner-border-sm" style="width: 1.25rem; height: 1.25rem;" aria-hidden="true"></div>' +
      '<span>' + escapeHtml(texto) + '</span>' +
      '</div>';
  } else if (tipo === 'Éxito') {
    html = '<div class="alert alert-success">' + escapeHtml(texto) + '</div>';
  } else if (tipo === 'Vacío') {
    html = '<div class="alert alert-info">' + escapeHtml(texto) + '</div>';
  } else {
    html = '<div class="alert alert-danger">' + escapeHtml(texto) + '</div>';
  }
  contenedor.innerHTML = html;
}

function mostrarError(err) {
  let texto = 'Error en la solicitud';
  if (err) {
    const partes = [];
    if (err.status !== undefined && err.status !== null) {
      partes.push(String(err.status));
    }
    if (err.codigo) {
      partes.push(err.codigo);
    }
    if (partes.length > 0) {
      texto = partes.join(' · ');
    }
    if (err.mensaje) {
      texto = texto ? texto + ' — ' + err.mensaje : err.mensaje;
    }
    if (err.detalles !== undefined && err.detalles !== null) {
      const detalle = JSON.stringify(err.detalles);
      texto = texto ? texto + ' — ' + detalle : detalle;
    }
  }
  mostrarEstado('Error', texto);
}

// ---------- Utilidades de datos ----------

function fechaHoy() {
  const hoy = new Date();
  const mes = String(hoy.getMonth() + 1).padStart(2, '0');
  const dia = String(hoy.getDate()).padStart(2, '0');
  return hoy.getFullYear() + '-' + mes + '-' + dia;
}

function claseBadge(estado) {
  if (estado === 'disponible') return 'bg-success';
  if (estado === 'prestado') return 'bg-warning';
  return 'bg-secondary';
}

// ---------- Render de la tabla ----------

function filaEquipo(e) {
  const botones = [];
  botones.push('<button type="button" class="btn btn-sm btn-primary" data-action="consultar" data-id="' + e.id + '">Consultar</button>');
  const puedePrestar = e.estado === 'disponible';
  botones.push('<button type="button" class="btn btn-sm btn-success" data-action="prestar" data-id="' + e.id + '"' + (puedePrestar ? '' : ' disabled') + '>Prestar</button>');
  if (e.estado === 'prestado') {
    botones.push('<button type="button" class="btn btn-sm btn-warning" data-action="cambiar-estado" data-id="' + e.id + '" data-estado="mantenimiento">Cambiar a mantenimiento</button>');
  } else if (e.estado === 'mantenimiento') {
    botones.push('<button type="button" class="btn btn-sm btn-warning" data-action="cambiar-estado" data-id="' + e.id + '" data-estado="disponible">Cambiar a disponible</button>');
  }
  botones.push('<button type="button" class="btn btn-sm btn-danger" data-action="eliminar" data-id="' + e.id + '">Eliminar</button>');
  return '<tr>' +
    '<td>' + e.id + '</td>' +
    '<td>' + escapeHtml(e.nombre) + '</td>' +
    '<td>' + escapeHtml(e.tipo) + '</td>' +
    '<td>' + escapeHtml(e.marca) + '</td>' +
    '<td>' + escapeHtml(e.modelo) + '</td>' +
    '<td>' + escapeHtml(e.numero_inventario) + '</td>' +
    '<td><span class="badge ' + claseBadge(e.estado) + '">' + escapeHtml(e.estado) + '</span></td>' +
    '<td>' + botones.join(' ') + '</td>' +
  '</tr>';
}

function renderizarEquipos(lista) {
  const tbody = document.getElementById('tbody-equipos');
  tbody.innerHTML = '';
  if (!Array.isArray(lista) || lista.length === 0) {
    mostrarEstado('Vacío', 'No hay equipos para mostrar');
    return;
  }
  tbody.innerHTML = lista.map(filaEquipo).join('');
  mostrarEstado('Éxito', lista.length + ' ' + (lista.length === 1 ? 'equipo' : 'equipos') + ' cargados');
}

function construirEndpoint(params) {
  let endpoint = '/equipos';
  const query = [];
  if (params && params.estado) query.push('estado=' + encodeURIComponent(params.estado));
  if (params && params.q) query.push('q=' + encodeURIComponent(params.q));
  if (query.length > 0) endpoint += '?' + query.join('&');
  return endpoint;
}

// ---------- Carga de datos ----------

async function cargarLista(params) {
  mostrarEstado('Cargando', 'Cargando equipos…');
  try {
    const datos = await solicitar(construirEndpoint(params || {}));
    renderizarEquipos(datos || []);
  } catch (err) {
    mostrarError(err);
  }
}

// ---------- Operaciones por fila ----------

async function verDetalle(id) {
  const eq = await solicitar('/equipos/' + id);
  const panel = document.getElementById('panel-detalle');
  const campos = [
    ['ID', eq.id],
    ['Nombre', eq.nombre],
    ['Tipo', eq.tipo],
    ['Marca', eq.marca],
    ['Modelo', eq.modelo],
    ['Inventario', eq.numero_inventario],
    ['Estado', eq.estado]
  ];
  const filas = campos
    .map(function (par) { return '<tr><th>' + escapeHtml(par[0]) + '</th><td>' + escapeHtml(par[1]) + '</td></tr>'; })
    .join('');
  panel.innerHTML = '<table class="table table-sm table-bordered mb-0"><tbody>' + filas + '</tbody></table>';
  mostrarEstado('Éxito', 'Detalle del equipo ' + id + ' cargado');
}

async function prestarEquipo(id) {
  const eq = await solicitar('/equipos/' + id);
  if (!eq || eq.estado !== 'disponible') {
    throw nuevoError(409, 'EQUIPO_NO_DISPONIBLE', 'El equipo no está disponible para préstamo', null);
  }
  const select = document.getElementById('usuario-select');
  const usuarioId = parseInt(select.value, 10);
  if (isNaN(usuarioId)) {
    throw nuevoError(400, 'USUARIO_INVALIDO', 'Selecciona un usuario válido', null);
  }
  const body = { usuario_id: usuarioId, equipo_id: id, fecha_prestamo: fechaHoy() };
  await solicitar('/prestamos', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  await cargarLista();
  mostrarEstado('Éxito', 'Préstamo registrado');
}

async function cambiarEstado(id, nuevoEstado) {
  await solicitar('/equipos/' + id, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ estado: nuevoEstado })
  });
  await cargarLista();
  mostrarEstado('Éxito', 'Equipo actualizado');
}

async function eliminarEquipo(id) {
  await solicitar('/equipos/' + id, { method: 'DELETE' });
  await cargarLista();
}

// ---------- Eventos ----------

document.addEventListener('click', async function (evento) {
  if (!evento.target || !evento.target.closest) {
    return;
  }
  const boton = evento.target.closest('button');
  if (!boton || !boton.dataset.action) {
    return;
  }
  const accion = boton.dataset.action;
  const id = boton.dataset.id;
  try {
    if (accion === 'consultar') {
      await verDetalle(id);
    } else if (accion === 'prestar') {
      await prestarEquipo(id);
    } else if (accion === 'cambiar-estado') {
      await cambiarEstado(id, boton.dataset.estado);
    } else if (accion === 'eliminar') {
      await eliminarEquipo(id);
    }
  } catch (err) {
    mostrarError(err);
  }
});

document.getElementById('btn-actualizar').addEventListener('click', function () {
  cargarLista();
});

document.getElementById('btn-ver-disponibles').addEventListener('click', function () {
  cargarLista({ estado: 'disponible' });
});

const buscarInput = document.getElementById('buscar');
let timeoutBuscar;
buscarInput.addEventListener('input', function () {
  clearTimeout(timeoutBuscar);
  const valor = buscarInput.value.trim();
  timeoutBuscar = setTimeout(function () {
    if (valor) {
      cargarLista({ q: valor });
    } else {
      cargarLista();
    }
  }, 300);
});

document.getElementById('form-registro').addEventListener('submit', async function (evento) {
  evento.preventDefault();
  const datos = {
    nombre: document.getElementById('nombre').value,
    tipo: document.getElementById('tipo').value,
    marca: document.getElementById('marca').value,
    modelo: document.getElementById('modelo').value,
    numero_inventario: document.getElementById('numero_inventario').value
  };
  try {
    await solicitar('/equipos', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos)
    });
    await cargarLista();
    mostrarEstado('Éxito', 'Equipo registrado correctamente');
    document.getElementById('form-registro').reset();
  } catch (err) {
    mostrarError(err);
  }
});

// Primera carga de la lista completa.
cargarLista();
