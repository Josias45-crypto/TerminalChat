const mensajes = document.getElementById("mensajes");
const entrada = document.getElementById("entrada");
const boton = document.getElementById("enviar");

function burbuja(clase, texto) {
  const div = document.createElement("div");
  div.className = "msg " + clase;
  div.textContent = texto;
  mensajes.appendChild(div);
  div.scrollIntoView();
  return div;
}

async function enviar() {
  const texto = entrada.value.trim();
  if (!texto) return;
  entrada.value = "";
  burbuja("tu", texto);
  const ia = burbuja("ia", "");

  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mensaje: texto }),
  });

  const lector = resp.body.getReader();
  const dec = new TextDecoder();
  while (true) {
    const { done, value } = await lector.read();
    if (done) break;
    ia.textContent += dec.decode(value, { stream: true });
    ia.scrollIntoView();
  }
}

boton.addEventListener("click", enviar);
entrada.addEventListener("keydown", (e) => { if (e.key === "Enter") enviar(); });
