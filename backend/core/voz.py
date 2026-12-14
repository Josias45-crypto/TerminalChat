"""Voz: TTS (Piper) y STT (faster-whisper) para el backend web."""
import io
import re
import subprocess
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_VOCES = RAIZ / "voces"

CATALOGO = [
    {"clave": "hombre", "etiqueta": "Hombre", "archivo": "es_ES-davefx-medium.onnx"},
    {"clave": "mujer",  "etiqueta": "Mujer",  "archivo": "es_ES-sharvard-medium.onnx", "speaker": 1},
    {"clave": "robot",  "etiqueta": "Robot",  "archivo": "es_ES-davefx-medium.onnx", "efecto": "robot"},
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
           "--length_scale", "0.85", "--sentence_silence", "0.1", "--noise_scale", "0.9", "--noise_w", "1.0"]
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


def _groq_key():
    try:
        from backend.core import storage
        return (storage.cargar_config().get("api_keys") or {}).get("groq") or None
    except Exception:
        return None


def transcribir_groq(path, api_key):
    """Transcribe en la nube con Groq (Whisper). Devuelve el texto."""
    import httpx
    with open(path, "rb") as f:
        r = httpx.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (Path(path).name, f)},
            data={"model": "whisper-large-v3-turbo", "language": "es", "response_format": "json"},
            timeout=60,
        )
    r.raise_for_status()
    return (r.json().get("text") or "").strip()


def preparar_stt():
    """Carga el modelo STT. Lanza RuntimeError con un mensaje claro si no se puede.
    Con key de Groq no hace falta modelo local."""
    if _groq_key():
        return None
    try:
        return _stt()
    except ImportError as e:
        raise RuntimeError("Falta faster-whisper en el servidor (pip install faster-whisper)") from e
    except Exception as e:
        raise RuntimeError(f"No se pudo cargar el modelo de transcripción: {str(e)[:150]}") from e


def transcribir(path):
    """Archivo de audio -> texto. Usa Groq si hay key; si no (o falla), faster-whisper local."""
    key = _groq_key()
    if key:
        try:
            return transcribir_groq(path, key)
        except Exception as e:
            print(f"[stt] Groq falló, usando local: {str(e)[:150]}")
    segs, _ = _stt().transcribe(path, language="es")
    return " ".join(s.text for s in segs).strip()
