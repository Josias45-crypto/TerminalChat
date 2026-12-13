// Selector de tema de color (aditivo). Colores en temas.css.
(() => {
  // [clave, nombre]  (las claves antiguas se conservan para no perder lo guardado)
  const TEMAS = [
    ["azul", "Cyber azul"], ["verde", "Matrix"], ["amber", "Ámbar"], ["hielo", "Azul hielo"],
    ["rojo", "Rojo alerta"], ["kali", "Kali"], ["synthwave", "Synthwave"], ["rosa", "Rosa neón"],
    ["gris", "Terminal gris"], ["nord", "Nord"],
    ["claro", "Claro"], ["solarized", "Solarized claro"], ["papel", "Papel / estudio"],
  ];
  const LISOS = ["papel"]; // temas con fondo liso (sin lluvia)
  const validos = TEMAS.map((t) => t[0]);

  function aplicar(t) {
    if (!validos.includes(t)) t = "azul";
    document.documentElement.dataset.tema = t;
    localStorage.setItem("tema", t);
    window.dispatchEvent(new CustomEvent("temachange", { detail: t }));
    if (typeof pintarMov === "function") pintarMov();
    return t;
  }

  // Interruptor de movimiento del fondo (lluvia animada / quieta)
  const btnMov = document.createElement("button");
  btnMov.id = "fondoMov"; btnMov.type = "button";
  let mov = localStorage.getItem("fondoMov") !== "0";
  function pintarMov() {
    const liso = LISOS.includes(document.documentElement.dataset.tema);
    btnMov.disabled = liso;
    btnMov.textContent = mov ? "❚❚" : "▶";
    btnMov.classList.toggle("parado", !mov);
    btnMov.title = liso ? "Este tema usa fondo liso"
      : mov ? "Fondo animado: clic para dejarlo quieto" : "Fondo quieto: clic para animarlo";
    btnMov.setAttribute("aria-label", btnMov.title);
  }
  btnMov.onclick = () => {
    mov = !mov;
    localStorage.setItem("fondoMov", mov ? "1" : "0");
    window.dispatchEvent(new CustomEvent("fondochange", { detail: mov }));
    pintarMov();
  };

  const zona = document.querySelector(".header-selects");
  if (!zona) return;
  const wrap = document.createElement("div");
  wrap.className = "select-wrap tema-wrap";
  wrap.title = "Tema de color y movimiento del fondo";
  const lbl = document.createElement("span");
  lbl.textContent = "TEMA";
  const sel = document.createElement("select");
  sel.id = "tema";
  sel.setAttribute("aria-label", "Tema de color");
  for (const [v, n] of TEMAS) {
    const op = document.createElement("option");
    op.value = v; op.textContent = n;
    sel.appendChild(op);
  }
  wrap.appendChild(lbl);
  wrap.appendChild(sel);
  wrap.appendChild(btnMov);
  // En móvil la cabecera no tiene sitio: el selector va al panel lateral
  const mq = window.matchMedia("(max-width: 600px)");
  const pie = document.querySelector("#lateral .side-footer");
  const colocar = () => {
    if (mq.matches && pie) pie.parentNode.insertBefore(wrap, pie);
    else zona.appendChild(wrap);
  };
  colocar();
  mq.addEventListener("change", colocar);

  sel.value = aplicar(localStorage.getItem("tema") || "azul");
  sel.addEventListener("change", () => aplicar(sel.value));
})();
