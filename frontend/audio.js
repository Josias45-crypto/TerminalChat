// Adjuntar notas de voz / archivos de audio: se transcriben con /api/stt
// y el texto se añade a la caja de entrada (aditivo, como imagenes.js).
(() => {
  const barra = document.getElementById("barra");
  const entrada = document.getElementById("entrada");
  if (!barra || !entrada) return;
  const MAX_MB = 25;

  const btn = document.createElement("button");
  btn.id = "btnAudio"; btn.type = "button";
  btn.title = "Adjuntar nota de voz (se transcribe al texto)";
  btn.textContent = "🎵";
  const destino = document.getElementById("voz-controles") || barra;
  destino.appendChild(btn);

  const input = document.createElement("input");
  input.type = "file"; input.accept = "audio/*,.ogg,.opus,.m4a,.mp3,.wav,.webm,.aac,.flac";
  input.multiple = true; input.style.display = "none";
  document.body.appendChild(input);

  let ocupado = false;

  // Aviso discreto sobre la barra (sustituye a alert())
  const aviso = document.createElement("div");
  aviso.id = "avisoAudio"; aviso.setAttribute("role", "status"); aviso.setAttribute("aria-live", "polite");
  barra.parentNode.insertBefore(aviso, barra);
  let tAviso = null;
  function avisar(txt, tipo, fijo) {
    clearTimeout(tAviso);
    aviso.textContent = txt;
    aviso.className = "visible" + (tipo ? " " + tipo : "");
    if (!fijo) tAviso = setTimeout(() => { aviso.className = ""; }, 4500);
  }

  function insertar(texto) {
    const actual = entrada.value.trim();
    entrada.value = actual ? actual + "\n" + texto : texto;
    entrada.dispatchEvent(new Event("input")); // reajusta la altura de la caja
    entrada.focus();
  }

  async function transcribir(files) {
    const audios = [...files].filter((f) => f.type.startsWith("audio/") || /\.(ogg|opus|m4a|mp3|wav|webm|aac|flac)$/i.test(f.name));
    if (ocupado) return;
    if (!audios.length) { avisar("Ese archivo no parece un audio (usa mp3, m4a, ogg, wav, webm…)", "error"); return; }
    ocupado = true;
    btn.textContent = "⏳"; btn.disabled = true;
    const placeholder = entrada.placeholder;
    entrada.placeholder = "Transcribiendo nota de voz…";
    try {
      for (const f of audios) {
        if (f.size > MAX_MB * 1024 * 1024) { avisar(`"${f.name}" pesa más de ${MAX_MB} MB`, "error"); continue; }
        avisar(`🎵 Transcribiendo "${f.name}"…`, "", true);
        const fd = new FormData();
        fd.append("archivo", f, f.name || "audio.webm");
        const r = await fetch("/api/stt", { method: "POST", body: fd });
        const d = await r.json().catch(() => ({}));
        if (!r.ok || d.error) { avisar(d.error || "No se pudo transcribir el audio", "error"); continue; }
        if (d.texto) { insertar(d.texto); avisar("Audio transcrito ✓", "ok"); }
        else avisar(`No se reconoció voz en "${f.name}"`, "error");
      }
    } catch (e) {
      avisar("Error al enviar el audio: " + e.message, "error");
    } finally {
      ocupado = false;
      btn.textContent = "🎵"; btn.disabled = false;
      entrada.placeholder = placeholder;
    }
  }

  btn.onclick = () => input.click();
  input.onchange = async () => { const fs = [...input.files]; input.value = ""; await transcribir(fs); };

  // Arrastrar un audio sobre la barra de escritura
  const esAudio = (e) => [...(e.dataTransfer?.items || [])].some((i) => i.kind === "file" && i.type.startsWith("audio/"));
  barra.addEventListener("dragover", (e) => { if (esAudio(e)) { e.preventDefault(); barra.classList.add("soltar-audio"); } });
  barra.addEventListener("dragleave", () => barra.classList.remove("soltar-audio"));
  barra.addEventListener("drop", (e) => {
    barra.classList.remove("soltar-audio");
    const fs = [...(e.dataTransfer?.files || [])];
    if (!fs.some((f) => f.type.startsWith("audio/"))) return;
    e.preventDefault();
    transcribir(fs);
  });

  const st = document.createElement("style");
  st.textContent = ".composer-area{position:relative}#avisoAudio{position:absolute;left:50%;transform:translate(-50%,6px);top:-26px;max-width:min(520px,90%);" +
    "padding:6px 12px;border-radius:6px;font:11px 'JetBrains Mono',monospace;color:var(--muted);background:var(--panel,#0b1423);" +
    "border:1px solid var(--border);opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;z-index:5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
    "#avisoAudio.visible{opacity:1;transform:translate(-50%,0)}#avisoAudio.error{color:#ff8292;border-color:#ff829255}#avisoAudio.ok{color:var(--cyan)}" +
    "#barra.soltar-audio{outline:2px dashed var(--cyan);outline-offset:3px}#btnAudio:disabled{opacity:.6;cursor:wait}" +
    "@media (max-width:600px){#btnAudio{display:none}}"; // en móvil la barra ya va justa
  document.head.appendChild(st);
})();
