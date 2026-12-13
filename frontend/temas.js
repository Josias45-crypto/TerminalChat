// Selector de tema de color (aditivo). Colores en temas.css.
(() => {
  const TEMAS = [
    ["verde", "Verde"], ["rojo", "Rojo"], ["azul", "Azul"], ["kali", "Kali"],
    ["amber", "Amber"], ["rosa", "Rosa"], ["claro", "Claro"],
  ];
  const validos = TEMAS.map((t) => t[0]);

  function aplicar(t) {
    if (!validos.includes(t)) t = "azul";
    document.documentElement.dataset.tema = t;
    localStorage.setItem("tema", t);
    window.dispatchEvent(new CustomEvent("temachange", { detail: t }));
    return t;
  }

  const zona = document.querySelector(".header-selects");
  if (!zona) return;
  const wrap = document.createElement("div");
  wrap.className = "select-wrap tema-wrap";
  wrap.title = "Tema de color";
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
