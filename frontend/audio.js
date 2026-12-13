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

  function insertar(texto) {
    const actual = entrada.value.trim();
    entrada.value = actual ? actual + "\n" + texto : texto;
    entrada.dispatchEvent(new Event("input")); // reajusta la altura de la caja
    entrada.focus();
  }

  async function transcribir(files) {
    const audios = [...files].filter((f) => f.type.startsWith("audio/") || /\.(ogg|opus|m4a|mp3|wav|webm|aac|flac)$/i.test(f.name));
    if (!audios.length || ocupado) return;
    ocupado = true;
    btn.textContent = "⏳"; btn.disabled = true;
    const placeholder = entrada.placeholder;
    entrada.placeholder = "Transcribiendo nota de voz…";
    try {
      for (const f of audios) {
        if (f.size > MAX_MB * 1024 * 1024) { alert(`"${f.name}" pesa más de ${MAX_MB} MB`); continue; }
        const fd = new FormData();
        fd.append("archivo", f, f.name || "audio.webm");
        const r = await fetch("/api/stt", { method: "POST", body: fd });
        const d = await r.json().catch(() => ({}));
        if (!r.ok || d.error) { alert(d.error || "No se pudo transcribir el audio"); continue; }
        if (d.texto) insertar(d.texto);
        else alert(`No se reconoció voz en "${f.name}"`);
      }
    } catch (e) {
      alert("Error al enviar el audio: " + e.message);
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
  st.textContent = "#barra.soltar-audio{outline:2px dashed var(--cyan);outline-offset:3px}#btnAudio:disabled{opacity:.6;cursor:wait}" +
    "@media (max-width:600px){#btnAudio{display:none}}"; // en móvil la barra ya va justa
  document.head.appendChild(st);
})();
