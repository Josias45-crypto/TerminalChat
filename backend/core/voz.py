"""Voz: texto a voz (Piper) y voz a texto (faster-whisper)."""
import queue
import re
import subprocess
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_VOCES = RAIZ / "voces"

CATALOGO = [
    {"clave": "davefx",   "etiqueta": "Hombre · David (España)",   "archivo": "es_ES-davefx-medium.onnx"},
    {"clave": "ald",      "etiqueta": "Hombre · Ald (México)",     "archivo": "es_MX-ald-medium.onnx"},
    {"clave": "claude",   "etiqueta": "Mujer · Claude (México)",   "archivo": "es_MX-claude-high.onnx"},
    {"clave": "sharvard", "etiqueta": "Mujer · Sharvard (España)", "archivo": "es_ES-sharvard-medium.onnx"},
]

WAV_SALIDA = "/tmp/tc_voz.wav"
WAV_ENTRADA = "/tmp/tc_in.wav"

_modelo_stt = None
_proc_grab = None
_cola = queue.Queue()
_worker = None


def _ruta(clave):
    for v in CATALOGO:
        if v["clave"] == clave:
            return DIR_VOCES / v["archivo"]
    return DIR_VOCES / CATALOGO[0]["archivo"]


def voces_disponibles():
    """Voces del catálogo que están descargadas."""
    return [v for v in CATALOGO if (DIR_VOCES / v["archivo"]).exists()]


def _stt():
    global _modelo_stt
    if _modelo_stt is None:
        from faster_whisper import WhisperModel
        _modelo_stt = WhisperModel("base", device="cpu", compute_type="int8")
    return _modelo_stt


def _limpiar(texto):
    t = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", texto)
    t = re.sub(r"[*#`_>|~]", "", t)
    return t.strip()


def _reproducir(texto, clave):
    voz = _ruta(clave)
    texto = _limpiar(texto)
    if not voz.exists() or not texto:
        return
    subprocess.run(["piper", "-m", str(voz), "-f", WAV_SALIDA],
                   input=texto.encode("utf-8"),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["aplay", "-q", WAV_SALIDA],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _consumidor():
    while True:
        texto, clave = _cola.get()
        try:
            _reproducir(texto, clave)
        finally:
            _cola.task_done()


def encolar(texto, clave="davefx"):
    global _worker
    if _worker is None:
        _worker = threading.Thread(target=_consumidor, daemon=True)
        _worker.start()
    _cola.put((texto, clave))


def extraer_frases(buffer):
    frases = []
    while True:
        m = re.search(r"[.!?\n]+", buffer)
        if not m:
            break
        frase = buffer[:m.end()].strip()
        buffer = buffer[m.end():]
        if frase:
            frases.append(frase)
    return frases, buffer


def hablar(texto, clave="davefx"):
    _reproducir(texto, clave)


def iniciar_grabacion():
    global _proc_grab
    _proc_grab = subprocess.Popen(
        ["arecord", "-f", "S16_LE", "-r", "16000", "-c", "1", WAV_ENTRADA],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def parar_y_transcribir():
    global _proc_grab
    if _proc_grab is None:
        return ""
    _proc_grab.terminate()
    _proc_grab.wait()
    _proc_grab = None
    segs, _ = _stt().transcribe(WAV_ENTRADA, language="es")
    return " ".join(s.text for s in segs).strip()
