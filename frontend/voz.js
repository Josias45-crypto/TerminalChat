(() => {
  const barra = document.getElementById("barra");
  const entrada = document.getElementById("entrada");
  if (!barra || !entrada) return;

  const cont = document.createElement("div");
  cont.id = "voz-controles";

  const btnMic = document.createElement("button");
  btnMic.id = "btnMic"; btnMic.type = "button"; btnMic.title = "Hablar"; btnMic.textContent = "🎤";

  const btnTTS = document.createElement("button");
  btnTTS.id = "btnTTS"; btnTTS.type = "button"; btnTTS.title = "Leer respuestas";
  let ttsOn = localStorage.getItem("tts") === "1";
  const pintarTTS = () => { btnTTS.textContent = ttsOn ? "🔊" : "🔇"; btnTTS.classList.toggle("on", ttsOn); };
  pintarTTS();
  btnTTS.onclick = () => {
    ttsOn = !ttsOn;
    localStorage.setItem("tts", ttsOn ? "1" : "0");
    pintarTTS();
    if (!ttsOn) limpiarCola();
  };

  const selVoz = document.createElement("select");
  selVoz.id = "selVoz"; selVoz.title = "Voz";

  cont.appendChild(btnMic);
  cont.appendChild(btnTTS);
  const inTono = document.createElement("input");
  inTono.id = "inTono"; inTono.type = "text"; inTono.title = "Tono de la voz de nube";
  inTono.placeholder = "cómo debe hablar, ej: seguro y con energía";
  inTono.value = localStorage.getItem("tono") || "";
  inTono.oninput = () => localStorage.setItem("tono", inTono.value);
  const pintarTono = () => { inTono.style.display = (selVoz.value || "").startsWith("nube:") ? "" : "none"; };

  cont.appendChild(selVoz);
  cont.appendChild(inTono);
  barra.insertBefore(cont, barra.firstChild);

  fetch("/api/voces").then((r) => r.json()).then((vs) => {
    selVoz.innerHTML = "";
    for (const v of vs) {
      const op = document.createElement("option");
      op.value = v.clave; op.textContent = v.etiqueta;
      selVoz.appendChild(op);
    }
    const g = localStorage.getItem("voz"); if (g) selVoz.value = g;
    if (!selVoz.value && selVoz.options.length) selVoz.selectedIndex = 0;
    pintarTono();
  });
  selVoz.onchange = () => { localStorage.setItem("voz", selVoz.value); pintarTono(); };
  pintarTono();

  // ---- cola de voz por frases ----
  let cola = [], reproduciendo = false, audioActual = null, yaDicho = 0, gen = 0, manual = false;

  function limpiarCola() {
    gen++; cola = []; yaDicho = 0; reproduciendo = false;
    if (audioActual) { try { audioActual.pause(); } catch (e) {} audioActual = null; }
  }

  async function arrancar() {
    if (reproduciendo || cola.length === 0) return;
    reproduciendo = true;
    const miGen = gen;
    const texto = cola.shift();
    try {
      const resp = await fetch("/api/tts", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texto, voz: selVoz.value || "hombre", instrucciones: inTono.value.trim() }),
      });
      const aviso = resp.headers.get("X-Voz-Aviso");
      if (aviso) { console.warn("Voz de nube no disponible, usando Piper:", aviso); selVoz.title = "Nube falló, usando Piper: " + aviso; }
      const blob = await resp.blob();
      if (miGen !== gen) { reproduciendo = false; return; }
      audioActual = new Audio(URL.createObjectURL(blob));
      audioActual.onended = () => { if (miGen === gen) { reproduciendo = false; arrancar(); } };
      audioActual.onerror = () => { if (miGen === gen) { reproduciendo = false; arrancar(); } };
      await audioActual.play();
    } catch (e) { reproduciendo = false; arrancar(); }
  }

  function encolar(texto, forzar) {
    const t = (texto || "").trim();
    if ((!ttsOn && !forzar) || t.length < 2) return;
    cola.push(t);
    arrancar();
  }

  function extraerFrases(acc) {
    let i = yaDicho, inicio = yaDicho;
    while (i < acc.length) {
      const c = acc[i], sig = acc[i + 1];
      const fin = ".!?…".includes(c) && sig !== undefined && /\s/.test(sig);
      const salto = c === "\n";
      if (fin || salto) {
        encolar(acc.slice(inicio, i + 1));
        inicio = i + 1;
      }
      i++;
    }
    yaDicho = inicio;
  }

  window.hablaInicio = () => { manual = false; limpiarCola(); };
  window.hablaTrozo = (acc) => { if (ttsOn && !manual) extraerFrases(acc); };
  window.hablaFin = (acc) => { if (ttsOn && !manual) encolar(acc.slice(yaDicho)); yaDicho = acc.length; };

  window.leerTexto = (texto) => { manual = true; limpiarCola(); encolar(texto || "", true); };

  // ---- STT ----
  let grabando = false, rec = null, trozos = [];
  btnMic.onclick = async () => {
    if (!grabando) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        rec = new MediaRecorder(stream);
        trozos = [];
        rec.ondataavailable = (e) => trozos.push(e.data);
        rec.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop());
          const blob = new Blob(trozos, { type: "audio/webm" });
          const fd = new FormData();
          fd.append("archivo", blob, "audio.webm");
          btnMic.textContent = "⏳";
          const r = await (await fetch("/api/stt", { method: "POST", body: fd })).json();
          btnMic.textContent = "🎤";
          if (r.texto) { entrada.value = r.texto; entrada.focus(); }
        };
        rec.start();
        grabando = true;
        btnMic.textContent = "⏹";
        btnMic.classList.add("on");
      } catch (e) { alert("No se pudo acceder al micrófono"); }
    } else {
      grabando = false;
      btnMic.classList.remove("on");
      rec.stop();
    }
  };
})();
