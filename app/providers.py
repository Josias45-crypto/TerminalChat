"""Conector único para modelos compatibles con la API de OpenAI.
Sirve para Ollama (local), OpenRouter y Groq (nube)."""
import json
import httpx

OLLAMA_URL = "http://localhost:11434"

PROVEEDORES = {
    "ollama":     {"base_url": f"{OLLAMA_URL}/v1",               "local": True},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1",   "local": False},
    "groq":       {"base_url": "https://api.groq.com/openai/v1", "local": False},
}


def ollama_activo() -> bool:
    """True si Ollama está corriendo en la laptop."""
    try:
        httpx.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        return True
    except httpx.HTTPError:
        return False


def modelos_ollama() -> list[str]:
    """Lista los modelos descargados en Ollama."""
    r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def chat_stream(proveedor, modelo, mensajes, api_key=None):
    """Envía la conversación y devuelve la respuesta en trozos (streaming)."""
    url = PROVEEDORES[proveedor]["base_url"] + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    datos = {"model": modelo, "messages": mensajes, "stream": True}

    with httpx.stream("POST", url, headers=headers, json=datos, timeout=120) as r:
        if r.status_code != 200:
            r.read()
            raise RuntimeError(f"Error {r.status_code}: {r.text[:300]}")
        for linea in r.iter_lines():
            if not linea.startswith("data: "):
                continue
            contenido = linea[6:]
            if contenido == "[DONE]":
                break
            opciones = json.loads(contenido).get("choices") or []
            if not opciones:
                continue
            delta = opciones[0]["delta"].get("content")
            if delta:
                yield delta
