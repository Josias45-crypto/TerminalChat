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
    "api_keys": {},
    "modelos_nube": [],        # [{"proveedor":..,"modelo":..,"etiqueta":..}]
    "proveedores_extra": {},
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
    for clave, valor in CONFIG_INICIAL.items():
        cfg.setdefault(clave, valor)
    return cfg


def guardar_api_key(proveedor, key):
    cfg = cargar_config()
    cfg["api_keys"][proveedor] = key.strip()
    guardar_config(cfg)


def agregar_proveedor(nombre, base_url, local=False):
    cfg = cargar_config()
    cfg["proveedores_extra"][nombre.strip()] = {
        "base_url": base_url.strip(), "local": local}
    guardar_config(cfg)


def agregar_modelo_nube(proveedor, modelo, etiqueta=""):
    """Guarda un modelo de nube con etiqueta. Si ya existe, actualiza la etiqueta."""
    cfg = cargar_config()
    modelo = modelo.strip()
    for m in cfg["modelos_nube"]:
        if m["proveedor"] == proveedor and m["modelo"] == modelo:
            m["etiqueta"] = etiqueta.strip()
            guardar_config(cfg)
            return
    cfg["modelos_nube"].append(
        {"proveedor": proveedor, "modelo": modelo, "etiqueta": etiqueta.strip()})
    guardar_config(cfg)


def borrar_modelo_nube(proveedor, modelo):
    cfg = cargar_config()
    cfg["modelos_nube"] = [
        m for m in cfg["modelos_nube"]
        if not (m["proveedor"] == proveedor and m["modelo"] == modelo)
    ]
    guardar_config(cfg)


def guardar_ultima(nombre):
    cfg = cargar_config()
    cfg["ultima_personalidad"] = nombre
    guardar_config(cfg)


def guardar_tema(nombre):
    """Recuerda el último tema de color elegido."""
    cfg = cargar_config()
    cfg["tema"] = nombre
    guardar_config(cfg)


def guardar_panel(oculto):
    """Recuerda si el panel de personalidad está oculto."""
    cfg = cargar_config()
    cfg["panel_oculto"] = bool(oculto)
    guardar_config(cfg)


def guardar_voz(activa=None, genero=None):
    """Recuerda si la voz está activa y qué voz (masculina/femenina)."""
    cfg = cargar_config()
    if activa is not None:
        cfg["voz_activa"] = bool(activa)
    if genero is not None:
        cfg["voz_genero"] = genero
    guardar_config(cfg)


def guardar_voz(activa=None, clave=None):
    """Recuerda si la voz está activa y qué voz (por clave)."""
    cfg = cargar_config()
    if activa is not None:
        cfg["voz_activa"] = bool(activa)
    if clave is not None:
        cfg["voz"] = clave
    guardar_config(cfg)
