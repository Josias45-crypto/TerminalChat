# TerminalChat

App de chat en la terminal (estilo hacker, verde) con panel lateral para
definir personalidades y reglas. Funciona con modelos locales (Ollama) y de
nube (OpenRouter, Groq o cualquier proveedor compatible con la API de OpenAI).

## Características
- Chat en terminal con interfaz Textual.
- Panel para crear, guardar, elegir y borrar personalidades.
- Modelos locales (🔒 todo se queda en la laptop) y de nube (☁ los datos salen).
- Agregar cualquier proveedor con su API key, sin tocar el código.
- Sin historial en disco: la conversación se borra al cerrar.

## Uso
    terminalchat

O desde la carpeta del proyecto:
    ./chat.sh

## Estructura
- `app/providers.py` — conector único a los modelos (streaming).
- `app/storage.py` — guarda personalidades y config/API keys.
- `app/ui.py` — interfaz del chat.
- `app/menu.py` — menú de inicio para elegir modelo.
- `app/main.py` — arranque.
- `personalidades/` — una personalidad por archivo (no se sube a GitHub).

## Dónde se guarda qué
- Personalidades: carpeta `personalidades/` del proyecto.
- API keys y config: `~/.config/terminalchat/config.json` (permisos 600).
