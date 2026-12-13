"""Voz: TTS (Piper) y STT (faster-whisper) para el backend web."""
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_VOCES = RAIZ / "voces"

CATALOGO = [
    {"clave": "davefx",   "etiqueta": "Hombre · David (España)",   "archivo": "es_ES-davefx-medium.onnx"},
    {"clave": "ald",      "etiqueta": "Hombre · Ald (México)",     "archivo": "es_MX-ald-medium.onnx"},
    {"clave": "claude",   "etiqueta": "Mujer · Claude (México)",   "archivo": "es_MX-claude-high.onnx"},
    {"clave": "sharvard", "etiqueta": "Mujer · Sharvard (España)", "archivo": "es_ES-sharvard-medium.onnx"},
]

_modelo_stt = None


def _ruta(clave):
    for v in CATALOGO:
        if v["clave"] == clave:
            return DIR_VOCES / v["archivo"]
    return DIR_VOCES / CATALOGO[0]["archivo"]


def voces_disponibles():
    return [{"clave": v["clave"], "etiqueta": v["etiqueta"]}
            for v in CATALOGO if (DIR_VOCES / v["archivo"]).exists()]


def _limpiar(texto):
    t = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", texto)
    t = re.sub(r"[*#`_>|~]", "", t)
    return t.strip()


def sintetizar(texto, clave="davefx"):
    """Texto -> bytes WAV (Piper)."""
    voz = _ruta(clave)
    texto = _limpiar(texto)
    if not voz.exists() or not texto:
        return b""
    salida = "/tmp/bc_tts.wav"
    subprocess.run(["piper", "-m", str(voz), "-f", salida],
                   input=texto.encode("utf-8"),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(salida, "rb") as f:
        return f.read()


def _stt():
    global _modelo_stt
    if _modelo_stt is None:
        from faster_whisper import WhisperModel
        _modelo_stt = WhisperModel("base", device="cpu", compute_type="int8")
    return _modelo_stt


def transcribir(path):
    """Archivo de audio -> texto."""
    segs, _ = _stt().transcribe(path, language="es")
    return " ".join(s.text for s in segs).strip()
