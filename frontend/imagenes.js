(() => {
  const barra = document.getElementById("barra");
  if (!barra) return;
  window.imgAdjuntos = [];

  const st = document.createElement("style");
  st.textContent =
    "#img-preview{display:flex;gap:.4rem;flex-wrap:wrap;max-height:72px;overflow:auto;width:100%;margin:0 0 .4rem}" +
    "#img-preview:empty{display:none}" +
    "#img-preview .thumb{position:relative;flex:0 0 auto}" +
    "#img-preview img{height:54px!important;width:auto!important;border-radius:8px;border:1px solid #1d2634}" +
    "#img-preview .quita{position:absolute;top:-6px;right:-6px;background:#e23;color:#fff;border:none;border-radius:50%;width:18px;height:18px;cursor:pointer;font-size:.7rem;line-height:1;padding:0}" +
    "#btnAdj{background:#121824;border:1px solid #1d2634;color:#e8eef6;border-radius:12px;padding:.6rem .7rem;cursor:pointer;font-size:1rem;line-height:1}" +
    ".msg .adj-img{display:block;max-width:240px!important;height:auto!important;border-radius:10px;margin-top:.4rem}";
  document.head.appendChild(st);

  const prev = document.createElement("div");
  prev.id = "img-preview";
  (barra.parentNode || barra).insertBefore(prev, barra);

  const btnAdj = document.createElement("button");
  btnAdj.id = "btnAdj"; btnAdj.type = "button"; btnAdj.title = "Adjuntar imagen"; btnAdj.textContent = "📎";
  const destino = document.getElementById("voz-controles") || barra;
  destino.appendChild(btnAdj);

  const input = document.createElement("input");
  input.type = "file"; input.accept = "image/*"; input.multiple = true; input.style.display = "none";
  document.body.appendChild(input);

  function render() {
    prev.innerHTML = "";
    window.imgAdjuntos.forEach((u, i) => {
      const t = document.createElement("div");
      t.className = "thumb";
      const im = document.createElement("img");
      im.src = u;
      const q = document.createElement("button");
      q.className = "quita"; q.textContent = "✕";
      q.onclick = () => { window.imgAdjuntos.splice(i, 1); render(); };
      t.appendChild(im); t.appendChild(q);
      prev.appendChild(t);
    });
  }

  window.limpiarAdjuntos = () => { window.imgAdjuntos = []; render(); };

  function aDataURL(file, max = 1024) {
    return new Promise((res) => {
      const fr = new FileReader();
      fr.onload = () => {
        const img = new Image();
        img.onload = () => {
          let w = img.width, h = img.height;
          if (w > max || h > max) { const r = Math.min(max / w, max / h); w = Math.round(w * r); h = Math.round(h * r); }
          const c = document.createElement("canvas");
          c.width = w; c.height = h;
          c.getContext("2d").drawImage(img, 0, 0, w, h);
          res(c.toDataURL("image/jpeg", 0.85));
        };
        img.src = fr.result;
      };
      fr.readAsDataURL(file);
    });
  }

  document.addEventListener("paste", async (e) => {
    const items = e.clipboardData && e.clipboardData.items;
    if (!items) return;
    for (const it of items) {
      if (it.type && it.type.startsWith("image/")) {
        const f = it.getAsFile();
        if (f) { const u = await aDataURL(f); window.imgAdjuntos.push(u); render(); }
      }
    }
  });

  btnAdj.onclick = () => input.click();
  input.onchange = async () => {
    for (const f of input.files) {
      const u = await aDataURL(f);
      window.imgAdjuntos.push(u);
    }
    input.value = "";
    render();
  };
})();
