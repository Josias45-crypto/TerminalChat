"""Guarda personalidades (en el proyecto) y config/API keys (en ~/.config)."""
import json
import os
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_PERSONALIDADES = RAIZ / "personalidades"
DIR_CONFIG = Path.home() / ".config" / "terminalchat"
ARCHIVO_CONFIG = DIR_CONFIG / "config.json"

CONFIG_INICIAL = {
    "predeterminado": {"proveedor": "ollama", "modelo": "gemma3:4b"},
    "api_keys": {},            # {"openrouter": "sk-...", "groq": "gsk_..."}
    "modelos_nube": [],        # [{"proveedor": "openrouter", "modelo": "..."}]
    "proveedores_extra": {},   # {"together": {"base_url": "...", "local": False}}
}

# ---------- Personalidades ----------

def _archivo(nombre):
    slug = re.sub(r"[^a-z0-9_-]", "_", nombre.lower().strip())
    return DIR_PERSONALIDADES / f"{slug}.json"


def listar_personalidades():
    DIR_PERSONALIDADES.mkdir(exist_ok=True)
    return [json.loads(f.read_text(encoding="utf-8"))
            for f in sorted(DIR_PERSONALIDADES.glob("*.json"))]


def guardar_personalidad(nombre, personalidad, reglas):
    DIR_PERSONALIDADES.mkdir(exist_ok=True)
    datos = {"nombre": nombre, "personalidad": personalidad, "reglas": reglas}
    _archivo(nombre).write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def borrar_personalidad(nombre):
    _archivo(nombre).unlink(missing_ok=True)


def prompt_sistema(p):
    """Convierte una personalidad en el mensaje 'system' para el modelo."""
    texto = p.get("personalidad", "").strip()
    if p.get("reglas", "").strip():
        texto += "\n\nReglas que debes cumplir siempre:\n" + p["reglas"].strip()
    return texto

# ---------- Configuración y API keys ----------

def guardar_config(cfg):
    DIR_CONFIG.mkdir(parents=True, exist_ok=True)
    ARCHIVO_CONFIG.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(ARCHIVO_CONFIG, 0o600)


def cargar_config():
    if not ARCHIVO_CONFIG.exists():
        guardar_config(CONFIG_INICIAL)
    cfg = json.loads(ARCHIVO_CONFIG.read_text(encoding="utf-8"))
    for clave, valor in CONFIG_INICIAL.items():   # completa claves nuevas
        cfg.setdefault(clave, valor)
    return cfg


def guardar_api_key(proveedor, key):
    cfg = cargar_config()
    cfg["api_keys"][proveedor] = key.strip()
    guardar_config(cfg)


def agregar_proveedor(nombre, base_url, local=False):
    """Registra un proveedor nuevo (cualquiera compatible con OpenAI)."""
    cfg = cargar_config()
    cfg["proveedores_extra"][nombre.strip()] = {
        "base_url": base_url.strip(), "local": local}
    guardar_config(cfg)


def agregar_modelo_nube(proveedor, modelo):
    cfg = cargar_config()
    item = {"proveedor": proveedor, "modelo": modelo.strip()}
    if item not in cfg["modelos_nube"]:
        cfg["modelos_nube"].append(item)
        guardar_config(cfg)


def guardar_ultima(nombre):
    """Recuerda la última personalidad usada."""
    cfg = cargar_config()
    cfg["ultima_personalidad"] = nombre
    guardar_config(cfg)
