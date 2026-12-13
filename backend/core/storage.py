"""Guarda personalidades (en el proyecto) y config/API keys (en ~/.config)."""
import json
import os
import re
import tempfile
import threading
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

_lock_config = threading.RLock()


def guardar_config(cfg):
    """Escritura atómica: archivo temporal (0600) + os.replace.
    Si algo falla a medias, el config anterior queda intacto."""
    with _lock_config:
        DIR_CONFIG.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=DIR_CONFIG, prefix=".config.", suffix=".tmp")
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, ARCHIVO_CONFIG)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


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


# ---------- Modelos de nube (gestión desde la web) ----------

class ErrorModelo(ValueError):
    """Dato inválido al gestionar modelos (se devuelve como 400/404/409)."""
    def __init__(self, msg, codigo=400):
        super().__init__(msg)
        self.codigo = codigo


def _validar_modelo(cfg, proveedores_validos, proveedor, modelo, etiqueta, ignorar=None):
    proveedor = (proveedor or "").strip()
    modelo = (modelo or "").strip()
    etiqueta = (etiqueta or "").strip()
    if proveedor not in proveedores_validos:
        raise ErrorModelo(f"Proveedor desconocido: {proveedor or '(vacío)'}")
    if not modelo:
        raise ErrorModelo("Falta el nombre del modelo")
    for i, m in enumerate(cfg["modelos_nube"]):
        if i != ignorar and m["proveedor"] == proveedor and m["modelo"] == modelo:
            raise ErrorModelo("Ese modelo ya está en la lista", 409)
    return {"proveedor": proveedor, "modelo": modelo, "etiqueta": etiqueta}


def listar_modelos_nube():
    return cargar_config()["modelos_nube"]


def crear_modelo_nube(proveedores_validos, proveedor, modelo, etiqueta=""):
    with _lock_config:
        cfg = cargar_config()
        m = _validar_modelo(cfg, proveedores_validos, proveedor, modelo, etiqueta)
        cfg["modelos_nube"].append(m)
        guardar_config(cfg)
        return m


def editar_modelo_nube(indice, proveedores_validos, proveedor, modelo, etiqueta=""):
    with _lock_config:
        cfg = cargar_config()
        if not 0 <= indice < len(cfg["modelos_nube"]):
            raise ErrorModelo("Ese modelo ya no existe", 404)
        m = _validar_modelo(cfg, proveedores_validos, proveedor, modelo, etiqueta, ignorar=indice)
        cfg["modelos_nube"][indice] = m
        guardar_config(cfg)
        return m


def borrar_modelo_nube_indice(indice):
    with _lock_config:
        cfg = cargar_config()
        if not 0 <= indice < len(cfg["modelos_nube"]):
            raise ErrorModelo("Ese modelo ya no existe", 404)
        cfg["modelos_nube"].pop(indice)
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
