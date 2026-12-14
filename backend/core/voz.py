"""Voz: TTS (Piper) y STT (faster-whisper) para el backend web."""
import io
import re
import subprocess
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_VOCES = RAIZ / "voces"

CATALOGO = [
    {"clave": "hombre", "etiqueta": "Hombre · España", "archivo": "es_ES-davefx-medium.onnx"},
    {"clave": "mujer",  "etiqueta": "Mujer · España",  "archivo": "es_ES-sharvard-medium.onnx", "speaker": 1},
    {"clave": "robot",  "etiqueta": "Robot · Hacker",  "archivo": "es_ES-davefx-medium.onnx", "efecto": "robot"},
]

_modelo_stt = None

_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
    "\U00002190-\U000021FF\U00002B00-\U00002BFF\U0000FE00-\U0000FE0F\U00002122\U00002139]",
    flags=re.UNICODE,
)


def _entrada(clave):
    for v in CATALOGO:
        if v["clave"] == clave:
            return v
    return CATALOGO[0]


def voces_disponibles():
    return [{"clave": v["clave"], "etiqueta": v["etiqueta"]}
            for v in CATALOGO if (DIR_VOCES / v["archivo"]).exists()]


def _limpiar(texto):
    t = texto
    t = re.sub(r"```.*?```", " ", t, flags=re.DOTALL)   # bloques de código
    t = re.sub(r"`[^`]*`", " ", t)                        # código en línea
    t = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", t)             # enlaces -> texto
    t = re.sub(r"https?://\S+", " ", t)                   # URLs sueltas
    t = re.sub(r"(?m)^\s*[-*]\s+", " ", t)                # viñetas al inicio
    t = re.sub(r"[*#_>|~]", "", t)                        # símbolos markdown
    t = _EMOJI.sub("", t)                                 # emojis
    t = re.sub(r"\s+", " ", t)                            # espacios de más
    return t.strip()


def _robotizar(wav_bytes):
    """Modulacion en anillo -> timbre metalico/robot, aun inteligible."""
    import numpy as np
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        ch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    datos = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    if len(datos) == 0:
        return wav_bytes
    t = np.arange(len(datos)) / fr
    anillo = datos * np.sin(2 * np.pi * 50 * t)
    mezcla = 0.7 * anillo + 0.5 * datos
    pico = np.max(np.abs(mezcla)) or 1.0
    mezcla = (mezcla / pico * 28000).astype(np.int16)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(sw); w.setframerate(fr)
        w.writeframes(mezcla.tobytes())
    return out.getvalue()


def sintetizar(texto, clave="hombre"):
    """Texto -> bytes WAV (Piper), con speaker/efecto opcional."""
    v = _entrada(clave)
    ruta = DIR_VOCES / v["archivo"]
    texto = _limpiar(texto)
    if not ruta.exists() or not texto:
        return b""
    salida = "/tmp/bc_tts.wav"
    cmd = ["piper", "-m", str(ruta), "-f", salida,
           "--length_scale", "0.85", "--sentence_silence", "0.1"]
    if v.get("speaker") is not None:
        cmd += ["-s", str(v["speaker"])]
    subprocess.run(cmd, input=texto.encode("utf-8"),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(salida, "rb") as f:
        audio = f.read()
    if v.get("efecto") == "robot":
        audio = _robotizar(audio)
    return audio


def _stt():
    global _modelo_stt
    if _modelo_stt is None:
        from faster_whisper import WhisperModel
        _modelo_stt = WhisperModel("base", device="cpu", compute_type="int8")
    return _modelo_stt


def preparar_stt():
    """Carga el modelo STT. Lanza RuntimeError con un mensaje claro si no se puede."""
    try:
        return _stt()
    except ImportError as e:
        raise RuntimeError("Falta faster-whisper en el servidor (pip install faster-whisper)") from e
    except Exception as e:
        raise RuntimeError(f"No se pudo cargar el modelo de transcripción: {str(e)[:150]}") from e


def transcribir(path):
    """Archivo de audio -> texto."""
    segs, _ = _stt().transcribe(path, language="es")
    return " ".join(s.text for s in segs).strip()
