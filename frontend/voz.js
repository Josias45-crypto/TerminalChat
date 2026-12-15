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

  // 🔁 bucle: al terminar de leer, vuelve a leer el último texto
  const btnBucle = document.createElement("button");
  btnBucle.id = "btnBucle"; btnBucle.type = "button"; btnBucle.title = "Repetir en bucle"; btnBucle.textContent = "🔁";
  let bucleOn = localStorage.getItem("bucle") === "1";
  const pintarBucle = () => btnBucle.classList.toggle("on", bucleOn);
  pintarBucle();
  btnBucle.onclick = () => { bucleOn = !bucleOn; localStorage.setItem("bucle", bucleOn ? "1" : "0"); pintarBucle(); };

  const selVoz = document.createElement("select");
  selVoz.id = "selVoz"; selVoz.title = "Voz";

  cont.appendChild(btnMic);
  cont.appendChild(btnTTS);
  cont.appendChild(btnBucle);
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

  // ---- cola de voz por frases (con prefetch) ----
  // Cada frase encolada pide su audio enseguida (máx. MAX_PARALELO a la vez),
  // así cuando le toca sonar ya está listo y no hay huecos.
  const MAX_PARALELO = 2;
  let cola = [], reproduciendo = false, audioActual = null, yaDicho = 0, gen = 0, manual = false;
  let activos = 0, control = new AbortController();
  let ultimoTexto = "", terminado = false;   // terminado: ya llegó todo el texto (no solo una pausa del stream)

  // La cola se vació: si el bucle está activo, volver a leer desde el principio
  function alVaciar() {
    if (!bucleOn || !terminado || !ultimoTexto) return;
    const miGen = gen;
    setTimeout(() => { if (miGen === gen && bucleOn && !reproduciendo && !cola.length) window.leerTexto(ultimoTexto); }, 400);
  }

  function limpiarCola() {
    gen++; cola = []; yaDicho = 0; reproduciendo = false; activos = 0;
    control.abort(); control = new AbortController();   // corta descargas de la respuesta anterior
    if (audioActual) { try { audioActual.pause(); } catch (e) {} audioActual = null; }
  }

  function pedir(item) {
    const miGen = gen;
    activos++;
    item.listo = fetch("/api/tts", {
      method: "POST", headers: { "Content-Type": "application/json" }, signal: control.signal,
      body: JSON.stringify({ texto: item.texto, voz: selVoz.value || "hombre", instrucciones: inTono.value.trim() }),
    }).then(async (resp) => {
      const aviso = resp.headers.get("X-Voz-Aviso");
      if (aviso) { console.warn("Voz de nube no disponible, usando Piper:", aviso); selVoz.title = "Nube falló, usando Piper: " + aviso; }
      return resp.ok ? await resp.blob() : null;
    }).catch(() => null).finally(() => {
      if (miGen === gen) { activos--; bombear(); }
    });
  }

  function bombear() {
    for (const item of cola) {
      if (activos >= MAX_PARALELO) break;
      if (!item.listo) pedir(item);
    }
  }

  async function arrancar() {
    if (reproduciendo) return;
    if (cola.length === 0) { alVaciar(); return; }
    reproduciendo = true;
    const miGen = gen;
    const item = cola[0];
    if (!item.listo) pedir(item);
    const blob = await item.listo;
    if (miGen !== gen) return;               // llegó otra respuesta: descartar
    cola.shift();
    bombear();
    if (!blob || !blob.size) { reproduciendo = false; arrancar(); return; }
    const url = URL.createObjectURL(blob);
    let hecho = false;
    const siguiente = () => {
      if (hecho) return; hecho = true;
      URL.revokeObjectURL(url);
      if (miGen === gen) { reproduciendo = false; arrancar(); }
    };
    audioActual = new Audio(url);
    audioActual.onended = siguiente;
    audioActual.onerror = siguiente;
    try { await audioActual.play(); } catch (e) { siguiente(); }
  }

  function encolar(texto, forzar) {
    const t = (texto || "").trim();
    if ((!ttsOn && !forzar) || t.length < 2) return;
    cola.push({ texto: t, listo: null });
    bombear();
    arrancar();
  }

  function extraerFrases(acc, forzar) {
    let i = yaDicho, inicio = yaDicho;
    while (i < acc.length) {
      const c = acc[i], sig = acc[i + 1];
      const fin = ".!?…".includes(c) && sig !== undefined && /\s/.test(sig);
      const salto = c === "\n";
      if (fin || salto) {
        encolar(acc.slice(inicio, i + 1), forzar);
        inicio = i + 1;
      }
      i++;
    }
    yaDicho = inicio;
  }

  window.hablaInicio = () => { manual = false; terminado = false; limpiarCola(); };
  window.hablaTrozo = (acc) => { if (ttsOn && !manual) extraerFrases(acc); };
  window.hablaFin = (acc) => {
    if (ttsOn && !manual) { ultimoTexto = acc || ""; terminado = true; encolar(acc.slice(yaDicho)); arrancar(); }
    yaDicho = acc.length;
  };

  // Botón 🔊 por mensaje: también por frases, para que empiece rápido con prefetch
  window.leerTexto = (texto) => {
    manual = true; limpiarCola();
    const t = texto || "";
    ultimoTexto = t; terminado = true;
    extraerFrases(t, true);
    encolar(t.slice(yaDicho), true);
    yaDicho = 0;
  };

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
