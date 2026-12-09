"""Conector único para modelos compatibles con la API de OpenAI.
Sirve para Ollama (local), OpenRouter, Groq o cualquier proveedor compatible."""
import json
import httpx

OLLAMA_URL = "http://localhost:11434"

# Proveedores conocidos de fábrica. Se pueden agregar más desde la app.
PROVEEDORES_BASE = {
    "ollama":     {"base_url": f"{OLLAMA_URL}/v1",               "local": True},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1",   "local": False},
    "groq":       {"base_url": "https://api.groq.com/openai/v1", "local": False},
}


def proveedores(cfg):
    """Mezcla los de fábrica con los que el usuario agregó en su config."""
    todos = dict(PROVEEDORES_BASE)
    for nombre, datos in cfg.get("proveedores_extra", {}).items():
        todos[nombre] = {"base_url": datos["base_url"],
                         "local": datos.get("local", False)}
    return todos


def ollama_activo() -> bool:
    try:
        httpx.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        return True
    except httpx.HTTPError:
        return False


def modelos_ollama() -> list[str]:
    r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def chat_stream(base_url, modelo, mensajes, api_key=None):
    """Envía la conversación y devuelve la respuesta en trozos (streaming)."""
    url = base_url.rstrip("/") + "/chat/completions"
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


def modelos_disponibles(cfg):
    """Lista todos los modelos usables (locales + nube) con sus datos."""
    provs = proveedores(cfg)
    entradas = []
    if ollama_activo():
        for m in modelos_ollama():
            entradas.append({
                "proveedor": "ollama", "modelo": m, "local": True,
                "base_url": provs["ollama"]["base_url"], "api_key": None,
                "etiqueta": ""})
    for item in cfg["modelos_nube"]:
        prov = item["proveedor"]
        if prov not in provs:
            continue
        entradas.append({
            "proveedor": prov, "modelo": item["modelo"],
            "local": provs[prov]["local"], "base_url": provs[prov]["base_url"],
            "api_key": cfg["api_keys"].get(prov),
            "etiqueta": item.get("etiqueta", "")})
    return entradas
