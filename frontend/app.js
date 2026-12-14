const lista = document.getElementById("lista");
const mensajesDiv = document.getElementById("mensajes");
const entrada = document.getElementById("entrada");
const boton = document.getElementById("enviar");
const btnNuevo = document.getElementById("nuevo");
const selModelo = document.getElementById("modelo");
const selPers = document.getElementById("personalidad");
const panelP = document.getElementById("panelP");

let chatActual = null;
let personalidades = [];
let editandoId = null;

function nuevaBurbuja(clase) {
  const div = document.createElement("div");
  div.className = "msg " + clase;
  mensajesDiv.appendChild(div);
  return div;
}

function addCopyCode(pre) {
  if (pre.querySelector(".copiar-code")) return;
  const b = document.createElement("button");
  b.className = "copiar-code";
  b.textContent = "copiar";
  b.onclick = () => {
    const code = pre.querySelector("code");
    navigator.clipboard.writeText(code ? code.innerText : pre.innerText);
    b.textContent = "copiado";
    setTimeout(() => (b.textContent = "copiar"), 1200);
  };
  pre.appendChild(b);
}

function actualizarIA(div, texto) {
  div._raw = texto;
  const html = window.marked ? marked.parse(texto || "") : (texto || "");
  div._cont.innerHTML = window.DOMPurify ? DOMPurify.sanitize(html) : html;
  div._cont.querySelectorAll("pre").forEach(addCopyCode);
}

function burbujaUsuario(texto, imagenes) {
  const div = nuevaBurbuja("tu");
  if (texto) {
    const p = document.createElement("div");
    p.textContent = texto;
    div.appendChild(p);
  }
  (imagenes || []).forEach((u) => {
    const im = document.createElement("img");
    im.src = u;
    im.className = "adj-img";
    div.appendChild(im);
  });
  div.scrollIntoView();
}

function burbujaIA(texto) {
  const div = nuevaBurbuja("ia");
  const cont = document.createElement("div");
  cont.className = "md";
  div.appendChild(cont);
  div._cont = cont;
  div._raw = "";
  const b = document.createElement("button");
  b.className = "copiar-msg";
  b.textContent = "⧉";
  b.title = "Copiar";
  b.onclick = () => {
    navigator.clipboard.writeText(div._raw || div.innerText);
    b.textContent = "✓";
    setTimeout(() => (b.textContent = "⧉"), 1200);
  };
  div.appendChild(b);
  const bl=document.createElement("button");bl.className="leer-msg";bl.textContent="🔊";bl.title="Leer";bl.onclick=()=>{if(window.leerTexto)window.leerTexto(div._raw||div.innerText);};div.appendChild(bl);
  actualizarIA(div, texto || "");
  div.scrollIntoView();
  return div;
}

async function cargarModelos() {
  const ms = await (await fetch("/api/modelos")).json();
  selModelo.innerHTML = "";
  for (const m of ms) {
    const op = document.createElement("option");
    op.value = m.proveedor + "|||" + m.modelo;
    op.textContent = (m.local ? "🔒 " : "☁ ") + m.modelo + (m.etiqueta ? " (" + m.etiqueta + ")" : "");
    selModelo.appendChild(op);
  }
  const g = localStorage.getItem("modelo");
  if (g) selModelo.value = g;
}
selModelo.addEventListener("change", () => localStorage.setItem("modelo", selModelo.value));

async function cargarPersonalidades() {
  personalidades = await (await fetch("/api/personalidades")).json();
  selPers.innerHTML = '<option value="">(sin personalidad)</option>';
  for (const p of personalidades) {
    const op = document.createElement("option");
    op.value = p.id;
    op.textContent = p.nombre;
    selPers.appendChild(op);
  }
  const g = localStorage.getItem("personalidad");
  if (g !== null) selPers.value = g; // "" = el usuario eligió "(sin personalidad)"
  else {
    // primera vez: El Arquitecto por defecto (punto de partida para crear otras)
    const arq = personalidades.find((p) => p.nombre === "El Arquitecto");
    if (arq) selPers.value = arq.id;
  }
  if (lista.children.length) cargarLista(); // refresca los nombres en la lista de chats
}
selPers.addEventListener("change", () => localStorage.setItem("personalidad", selPers.value));

function sistemaActual() {
  const p = personalidades.find((x) => String(x.id) === selPers.value);
  return p ? p.sistema : "";
}

document.getElementById("editarP").onclick = () => {
  panelP.classList.toggle("oculto");
  const p = personalidades.find((x) => String(x.id) === selPers.value);
  editandoId = p ? p.id : null;
  document.getElementById("pNombre").value = p ? p.nombre : "";
  document.getElementById("pSistema").value = p ? p.sistema : "";
};
document.getElementById("pNueva").onclick = () => {
  editandoId = null;
  document.getElementById("pNombre").value = "";
  document.getElementById("pSistema").value = "";
};
document.getElementById("pGuardar").onclick = async () => {
  const nombre = document.getElementById("pNombre").value.trim();
  const sistema = document.getElementById("pSistema").value;
  if (!nombre) { document.getElementById("pNombre").focus(); alert("Ponle un nombre a la personalidad"); return; }
  const resp = await fetch("/api/personalidades", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: editandoId, nombre, sistema }),
  });
  if (!resp.ok) { alert("No se pudo guardar la personalidad (" + resp.status + ")"); return; }
  const r = await resp.json();
  await cargarPersonalidades();
  selPers.value = r.id;
  localStorage.setItem("personalidad", r.id);
  panelP.classList.add("oculto");
};
document.getElementById("pBorrar").onclick = async () => {
  const id = editandoId || selPers.value;
  if (!id) return;
  if (!confirm("¿Eliminar esta personalidad?")) return;
  await fetch("/api/personalidades/" + id, { method: "DELETE" });
  editandoId = null;
  selPers.value = "";
  localStorage.setItem("personalidad", "");
  await cargarPersonalidades();
  panelP.classList.add("oculto");
};
document.getElementById("pCerrar").onclick = () => panelP.classList.add("oculto");
// si el panel está abierto y cambias de PERSONA, carga esa para editarla
selPers.addEventListener("change", () => {
  if (panelP.classList.contains("oculto")) return;
  const p = personalidades.find((x) => String(x.id) === selPers.value);
  editandoId = p ? p.id : null;
  document.getElementById("pNombre").value = p ? p.nombre : "";
  document.getElementById("pSistema").value = p ? p.sistema : "";
});

// ---- Cada chat recuerda su modelo y su personalidad ----
function seleccionActual() {
  const v = selModelo.value || "";
  const [proveedor, modelo] = v.includes("|||") ? v.split("|||") : ["", ""];
  return {
    proveedor: proveedor || null,
    modelo: modelo || null,
    personalidad_id: selPers.value ? Number(selPers.value) : null,
  };
}

function etiquetaChat(c) {
  const partes = [];
  if (c.modelo) partes.push(c.modelo.split("/").pop());
  const p = personalidades.find((x) => x.id === c.personalidad_id);
  if (p) partes.push(p.nombre);
  return partes.join(" · ");
}

// Ajusta MODEL y PERSONA a lo guardado en el chat (sin tocar la preferencia global)
function aplicarConfigChat(c) {
  if (!c.modelo && c.personalidad_id == null) return; // chat antiguo sin datos
  if (c.proveedor && c.modelo) {
    const v = c.proveedor + "|||" + c.modelo;
    if ([...selModelo.options].some((o) => o.value === v)) selModelo.value = v;
  }
  const pid = c.personalidad_id == null ? "" : String(c.personalidad_id);
  selPers.value = [...selPers.options].some((o) => o.value === pid) ? pid : "";
}

async function guardarConfigChat() {
  if (!chatActual) return;
  const sel = seleccionActual();
  if (!sel.modelo) return; // p. ej. la opción "Gestionar modelos…"
  await fetch("/api/chats/" + chatActual, {
    method: "PATCH", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(sel),
  });
  cargarLista();
}
selModelo.addEventListener("change", guardarConfigChat);
selPers.addEventListener("change", guardarConfigChat);

async function cargarLista() {
  const chats = await (await fetch("/api/chats")).json();
  lista.innerHTML = "";
  for (const c of chats) {
    const item = document.createElement("div");
    item.className = "chat-item" + (c.id === chatActual ? " activo" : "");
    const t = document.createElement("span");
    t.textContent = c.titulo;
    const meta = etiquetaChat(c);
    if (meta) {
      const sm = document.createElement("small");
      sm.className = "chat-meta";
      sm.textContent = meta;
      t.appendChild(sm);
      t.title = c.titulo + "\n" + meta;
    }
    t.onclick = () => abrirChat(c.id);
    const x = document.createElement("button");
    x.className = "borrar";
    x.textContent = "✕";
    x.onclick = async (e) => {
      e.stopPropagation();
      await fetch("/api/chats/" + c.id, { method: "DELETE" });
      if (chatActual === c.id) { chatActual = null; mensajesDiv.innerHTML = ""; }
      cargarLista();
    };
    item.appendChild(t);
    item.appendChild(x);
    lista.appendChild(item);
  }
}

async function abrirChat(id) {
  chatActual = id;
  const data = await (await fetch("/api/chats/" + id)).json();
  aplicarConfigChat(data);
  mensajesDiv.innerHTML = "";
  for (const m of data.mensajes) {
    if (m.rol === "user") burbujaUsuario(m.contenido);
    else burbujaIA(m.contenido);
  }
  cargarLista();
}

async function nuevoChat() {
  const c = await (await fetch("/api/chats", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(seleccionActual()),
  })).json();
  chatActual = c.id;
  mensajesDiv.innerHTML = "";
  await cargarLista();
}

async function enviar() {
  const texto = entrada.value.trim();
  const adjuntos = (window.imgAdjuntos || []).slice();
  if (!texto && adjuntos.length === 0) return;
  if (!chatActual) await nuevoChat();
  entrada.value = ""; entrada.style.height = "auto";
  if (window.limpiarAdjuntos) window.limpiarAdjuntos();
  burbujaUsuario(texto, adjuntos);
  const ia = burbujaIA("");
  const [proveedor, modelo] = (selModelo.value || "|||").split("|||");
  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ conversacion_id: chatActual, mensaje: texto, proveedor, modelo, sistema: sistemaActual(), personalidad_id: seleccionActual().personalidad_id, imagenes: adjuntos }),
  });
  const lector = resp.body.getReader();
  const dec = new TextDecoder();
  let acc = "";
  if (window.hablaInicio) window.hablaInicio();
  while (true) {
    const { done, value } = await lector.read();
    if (done) break;
    acc += dec.decode(value, { stream: true });
    actualizarIA(ia, acc);
    if (window.hablaTrozo) window.hablaTrozo(acc);
    ia.scrollIntoView();
  }
  if (window.hablaFin) window.hablaFin(acc);
  cargarLista();
}

boton.addEventListener("click", enviar);
entrada.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar(); } });
btnNuevo.addEventListener("click", nuevoChat);

cargarModelos();
cargarPersonalidades();
cargarLista();

// auto-crecer la caja de texto
entrada.addEventListener("input", () => {
  entrada.style.height = "auto";
  entrada.style.height = Math.min(entrada.scrollHeight, 140) + "px";
});

// Dictado por voz (helper F1): sondea y envía solo
setInterval(async () => {
  try {
    const r = await (await fetch("/api/voz-entrada")).json();
    if (r.texto) {
      entrada.value = entrada.value ? (entrada.value + " " + r.texto) : r.texto;
      enviar();
    }
  } catch (e) {}
}, 1000);
