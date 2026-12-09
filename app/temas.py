"""Temas de color para toda la app. Se cambian con Ctrl+P → 'Change theme'."""
from textual.theme import Theme

from app import storage

TEMAS = [
    Theme(name="hacker-green", dark=True,
          background="#000000", surface="#0a140a", panel="#0f1f0f",
          foreground="#00ff41", primary="#00ff41", secondary="#00e5ff",
          accent="#9dff00", success="#00ff41", warning="#ffb000", error="#ff4b4b"),
    Theme(name="hacker-red", dark=True,
          background="#0a0000", surface="#160404", panel="#1f0808",
          foreground="#ff4b4b", primary="#ff2b2b", secondary="#ff9e00",
          accent="#ff8a8a", success="#4bff6b", warning="#ffcc00", error="#ff2b2b"),
    Theme(name="hacker-blue", dark=True,
          background="#00070f", surface="#04101f", panel="#06182b",
          foreground="#00e5ff", primary="#00b3ff", secondary="#7b5cff",
          accent="#66f0ff", success="#00ffaa", warning="#ffc400", error="#ff5b7b"),
    Theme(name="kali", dark=True,
          background="#0b1016", surface="#121a24", panel="#17212e",
          foreground="#c7e6ff", primary="#1793d1", secondary="#a277ff",
          accent="#00d7af", success="#4bd37b", warning="#ffb454", error="#ff5370"),
    Theme(name="amber", dark=True,
          background="#0d0a00", surface="#1a1300", panel="#241a00",
          foreground="#ffb000", primary="#ff9e00", secondary="#ffd37a",
          accent="#ffd37a", success="#b5ff00", warning="#ffcc00", error="#ff5b2b"),
    Theme(name="rosa", dark=False,
          background="#fff0f6", surface="#ffe0ee", panel="#ffd0e4",
          foreground="#5a1030", primary="#e5398a", secondary="#9b2fae",
          accent="#c71585", success="#1a9e5a", warning="#c47f00", error="#d12b4b"),
    Theme(name="claro", dark=False,
          background="#f5f5f5", surface="#e8e8e8", panel="#dcdcdc",
          foreground="#1a1a1a", primary="#0066cc", secondary="#008060",
          accent="#cc0066", success="#1a7f37", warning="#9a6700", error="#cf222e"),
]


def aplicar(app):
    """Registra los temas, aplica el guardado y persiste cada cambio."""
    for t in TEMAS:
        app.register_theme(t)
    nombres = [t.name for t in TEMAS]
    guardado = storage.cargar_config().get("tema", "hacker-green")
    app.theme = guardado if guardado in nombres else "hacker-green"
    try:
        app.theme_changed_signal.subscribe(app, lambda t: storage.guardar_tema(t.name))
    except Exception:
        pass
