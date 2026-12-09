"""Punto de entrada de TerminalChat."""
from app import storage
from app.providers import ollama_activo
from app.ui import ChatApp


def main():
    cfg = storage.cargar_config()
    pred = cfg["predeterminado"]
    if pred["proveedor"] == "ollama" and not ollama_activo():
        print("⚠ Ollama no está corriendo. Inícialo con: ollama serve")
        return
    ChatApp(pred["proveedor"], pred["modelo"]).run()


if __name__ == "__main__":
    main()
