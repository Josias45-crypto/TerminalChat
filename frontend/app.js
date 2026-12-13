const lista = document.getElementById("lista");
const mensajesDiv = document.getElementById("mensajes");
const entrada = document.getElementById("entrada");
const boton = document.getElementById("enviar");
const btnNuevo = document.getElementById("nuevo");
const selModelo = document.getElementById("modelo");

let chatActual = null;

function burbuja(clase, texto) {
  const div = document.createElement("div");
  div.className = "msg " + clase;
  div.textContent = texto;
  mensajesDiv.appendChild(div);
  div.scrollIntoView();
  return div;
}

async function cargarModelos() {
  const ms = await (await fetch("/api/modelos")).json();
  selModelo.innerHTML = "";
  for (const m of ms) {
    const op = document.createElement("option");
    op.value = m.proveedor + "|||" + m.modelo;
    const icono = m.local ? "🔒" : "☁";
    op.textContent = icono + " " + m.modelo + (m.etiqueta ? " (" + m.etiqueta + ")" : "");
    selModelo.appendChild(op);
  }
  const guardado = localStorage.getItem("modelo");
  if (guardado) selModelo.value = guardado;
}
selModelo.addEventListener("change", () => localStorage.setItem("modelo", selModelo.value));

async function cargarLista() {
  const chats = await (await fetch("/api/chats")).json();
  lista.innerHTML = "";
  for (const c of chats) {
    const item = document.createElement("div");
    item.className = "chat-item" + (c.id === chatActual ? " activo" : "");
    const t = document.createElement("span");
    t.textContent = c.titulo;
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
  mensajesDiv.innerHTML = "";
  for (const m of data.mensajes) burbuja(m.rol === "user" ? "tu" : "ia", m.contenido);
  cargarLista();
}

async function nuevoChat() {
  const c = await (await fetch("/api/chats", { method: "POST" })).json();
  chatActual = c.id;
  mensajesDiv.innerHTML = "";
  await cargarLista();
}

async function enviar() {
  const texto = entrada.value.trim();
  if (!texto) return;
  if (!chatActual) await nuevoChat();
  entrada.value = "";
  burbuja("tu", texto);
  const ia = burbuja("ia", "");
  const [proveedor, modelo] = (selModelo.value || "|||").split("|||");
  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ conversacion_id: chatActual, mensaje: texto, proveedor, modelo }),
  });
  const lector = resp.body.getReader();
  const dec = new TextDecoder();
  while (true) {
    const { done, value } = await lector.read();
    if (done) break;
    ia.textContent += dec.decode(value, { stream: true });
    ia.scrollIntoView();
  }
  cargarLista();
}

boton.addEventListener("click", enviar);
entrada.addEventListener("keydown", (e) => { if (e.key === "Enter") enviar(); });
btnNuevo.addEventListener("click", nuevoChat);

cargarModelos();
cargarLista();
