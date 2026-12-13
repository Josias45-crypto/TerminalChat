// Gestión de modelos de nube desde la web (aditivo).
// Se abre con la opción "⚙ Gestionar modelos…" al final del selector MODEL.
(() => {
  const principal = document.getElementById("principal");
  const selModelo = document.getElementById("modelo");
  if (!principal || !selModelo) return;
  const GESTIONAR = "__gestionar_modelos__";

  const st = document.createElement("style");
  st.textContent = `
    #principal > #panelM { position:absolute; top:87px; right:20px; z-index:31; width:min(460px, calc(100% - 30px));
      max-height:calc(100% - 100px); overflow-y:auto; padding:23px; display:flex; flex-direction:column; gap:12px;
      background:var(--panel, #0b1423); border:1px solid color-mix(in srgb, var(--blue) 35%, var(--border)); border-radius:10px; box-shadow:0 20px 70px #000a; }
    #principal > #panelM.oculto { display:none; }
    #panelM label { color:var(--muted); font:10px 'JetBrains Mono', monospace; letter-spacing:1px; }
    #panelM input, #panelM select { width:100%; padding:10px 12px; color:var(--text); background:var(--bg); border:1px solid var(--border); border-radius:6px; outline:none; font-size:12px; }
    #panelM input:focus, #panelM select:focus { border-color:var(--blue); }
    #panelM .m-lista { display:flex; flex-direction:column; gap:6px; max-height:220px; overflow-y:auto; }
    #panelM .m-item { display:flex; align-items:center; gap:8px; padding:8px 10px; border:1px solid var(--border); border-radius:6px; font-size:12px; }
    #panelM .m-item.editando { border-color:var(--blue); }
    #panelM .m-item .m-txt { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:var(--text); }
    #panelM .m-item .m-prov { color:var(--cyan); font:10px 'JetBrains Mono', monospace; margin-right:6px; }
    #panelM .m-item .m-et { color:var(--muted); }
    #panelM .m-item button { background:none; border:none; color:var(--muted); cursor:pointer; font-size:13px; padding:2px 4px; }
    #panelM .m-item button:hover { color:var(--text); }
    #panelM .m-item button.m-del:hover { color:#ff7183; }
    #panelM .m-vacio, #panelM .m-aviso { color:var(--muted); font-size:11px; }
    #panelM .m-aviso { min-height:14px; }
    #panelM .m-aviso.error { color:#ff8292; }
    #panelM .m-fila { display:grid; grid-template-columns:130px 1fr; gap:8px; }
    #panelM #mGuardar { background:var(--blue); border-color:var(--blue); color:#fff; }
    @media (max-width:600px) { #principal > #panelM { top:73px; right:8px; padding:15px; } #panelM .m-fila { grid-template-columns:1fr; } }
  `;
  document.head.appendChild(st);

  const panel = document.createElement("div");
  panel.id = "panelM";
  panel.className = "oculto";
  panel.innerHTML = `
    <div class="personality-heading">
      <div>
        <span class="panel-eyebrow">MODEL REGISTRY</span>
        <h3>Modelos de nube</h3>
      </div>
      <div class="panel-symbol">☁</div>
    </div>
    <div class="m-lista"></div>
    <div class="m-fila">
      <div><label for="mProv">PROVEEDOR</label><select id="mProv"></select></div>
      <div><label for="mModelo">MODELO</label><input id="mModelo" placeholder="p. ej. llama-3.3-70b-versatile" autocomplete="off"></div>
    </div>
    <label for="mEtiqueta">ETIQUETA (opcional)</label>
    <input id="mEtiqueta" placeholder="p. ej. rápido, visión, gratis…" autocomplete="off">
    <div class="m-aviso"></div>
    <div class="pbtns">
      <button id="mNuevo" type="button">＋ Nuevo</button>
      <button id="mGuardar" type="button">Añadir modelo</button>
      <button id="mCerrar" type="button">Cerrar</button>
    </div>`;
  principal.appendChild(panel);

  const $ = (s) => panel.querySelector(s);
  const lista = $(".m-lista"), mProv = $("#mProv"), mModelo = $("#mModelo"),
        mEtiqueta = $("#mEtiqueta"), aviso = $(".m-aviso"), mGuardar = $("#mGuardar");
  let modelos = [], provs = [], editando = null;

  function avisar(txt, error) { aviso.textContent = txt || ""; aviso.classList.toggle("error", !!error); }

  function limpiarForm() {
    editando = null;
    mModelo.value = ""; mEtiqueta.value = "";
    mGuardar.textContent = "Añadir modelo";
    avisoKey();
    pintar();
  }

  function avisoKey() {
    const p = provs.find((x) => x.nombre === mProv.value);
    if (p && !p.local && !p.tiene_key) avisar("Aviso: " + p.nombre + " no tiene API key en el config.", false);
    else avisar("");
  }

  function pintar() {
    lista.innerHTML = "";
    if (!modelos.length) {
      lista.innerHTML = '<div class="m-vacio">No hay modelos de nube todavía.</div>';
      return;
    }
    modelos.forEach((m, i) => {
      const it = document.createElement("div");
      it.className = "m-item" + (i === editando ? " editando" : "");
      const t = document.createElement("span");
      t.className = "m-txt";
      const pv = document.createElement("span"); pv.className = "m-prov"; pv.textContent = m.proveedor;
      const md = document.createElement("span"); md.textContent = m.modelo;
      t.append(pv, md);
      if (m.etiqueta) { const et = document.createElement("span"); et.className = "m-et"; et.textContent = " (" + m.etiqueta + ")"; t.append(et); }
      t.title = m.proveedor + " · " + m.modelo + (m.etiqueta ? " (" + m.etiqueta + ")" : "");
      const ed = document.createElement("button"); ed.type = "button"; ed.title = "Editar"; ed.textContent = "✎";
      ed.onclick = () => {
        editando = i;
        mProv.value = m.proveedor; mModelo.value = m.modelo; mEtiqueta.value = m.etiqueta || "";
        mGuardar.textContent = "Guardar cambios";
        avisoKey(); pintar(); mModelo.focus();
      };
      const del = document.createElement("button"); del.type = "button"; del.className = "m-del"; del.title = "Eliminar"; del.textContent = "✕";
      del.onclick = async () => {
        if (!confirm("¿Eliminar " + m.modelo + "?")) return;
        const r = await fetch("/api/modelos_nube/" + i, { method: "DELETE" });
        if (!r.ok) { avisar((await r.json()).error || "No se pudo eliminar", true); return; }
        await recargar(); limpiarForm(); avisar("Modelo eliminado.");
      };
      it.append(t, ed, del);
      lista.appendChild(it);
    });
  }

  async function recargar() {
    const d = await (await fetch("/api/modelos_nube")).json();
    modelos = d.modelos || [];
    provs = d.proveedores || [];
    const actual = mProv.value;
    mProv.innerHTML = "";
    for (const p of provs) {
      const op = document.createElement("option");
      op.value = p.nombre;
      op.textContent = p.nombre + (p.local ? " (local)" : p.tiene_key ? "" : " — sin key");
      mProv.appendChild(op);
    }
    if (actual) mProv.value = actual;
    if (!mProv.value) { const nube = provs.find((p) => !p.local); if (nube) mProv.value = nube.nombre; }
    pintar();
    // refresca el selector MODEL (función global de app.js)
    if (typeof cargarModelos === "function") await cargarModelos();
  }

  mGuardar.onclick = async () => {
    const datos = { proveedor: mProv.value, modelo: mModelo.value.trim(), etiqueta: mEtiqueta.value.trim() };
    if (!datos.modelo) { avisar("Escribe el nombre del modelo.", true); mModelo.focus(); return; }
    const nuevo = editando === null;
    const r = await fetch("/api/modelos_nube" + (nuevo ? "" : "/" + editando), {
      method: nuevo ? "POST" : "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    if (!r.ok) {
      let msg = "Error " + r.status;
      try { msg = (await r.json()).error || msg; } catch (e) {}
      avisar(msg, true); return;
    }
    await recargar();
    limpiarForm();
    avisar(nuevo ? "Modelo añadido." : "Cambios guardados.");
  };
  $("#mNuevo").onclick = () => { limpiarForm(); mModelo.focus(); };
  $("#mCerrar").onclick = () => panel.classList.add("oculto");
  mProv.onchange = avisoKey;

  async function abrir() {
    const pp = document.getElementById("panelP");
    if (pp) pp.classList.add("oculto");
    panel.classList.remove("oculto");
    await recargar();
    limpiarForm();
  }
  window.abrirPanelModelos = abrir;
  const btnP = document.getElementById("editarP");
  if (btnP) btnP.addEventListener("click", () => panel.classList.add("oculto"));

  // Opción "Gestionar modelos…" al final de MODEL (se re-añade si la lista se recarga)
  function asegurarOpcion() {
    if (selModelo.querySelector(`option[value="${GESTIONAR}"]`)) return;
    const op = document.createElement("option");
    op.value = GESTIONAR;
    op.textContent = "⚙ Gestionar modelos…";
    selModelo.appendChild(op);
  }
  new MutationObserver(asegurarOpcion).observe(selModelo, { childList: true });
  asegurarOpcion();

  let anterior = selModelo.value;
  selModelo.addEventListener("focus", () => { if (selModelo.value !== GESTIONAR) anterior = selModelo.value; });
  selModelo.addEventListener("change", () => {
    if (selModelo.value !== GESTIONAR) { anterior = selModelo.value; return; }
    // vuelve al modelo que estaba y no lo guardes como elegido
    const opAnterior = [...selModelo.options].find((o) => o.value === anterior && o.value !== GESTIONAR);
    selModelo.value = opAnterior ? anterior : (selModelo.options[0] ? selModelo.options[0].value : "");
    localStorage.setItem("modelo", selModelo.value);
    abrir();
  });
})();
