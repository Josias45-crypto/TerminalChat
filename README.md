# TerminalChat

App de chat en la terminal (estilo hacker, verde) con panel lateral para
definir personalidades y reglas. Funciona con modelos locales (Ollama) y de
nube (OpenRouter, Groq o cualquier proveedor compatible con la API de OpenAI).

## Características
- Chat en terminal con interfaz Textual.
- Panel para crear, guardar, elegir y borrar personalidades.
- Modelos locales (todo se queda en tu máquina) y de nube (los datos salen).
- Agregar cualquier proveedor con su API key, sin tocar el código.
- Sin historial en disco: la conversación se borra al cerrar.

## Requisitos
- Linux (probado en Ubuntu) con Python 3.10 o superior.
- Para modelos locales: Ollama (ver más abajo). Es opcional.
- Para modelos de nube: una API key del proveedor que quieras.

Puedes usar la app solo con modelos de nube (sin instalar Ollama),
solo con modelos locales, o con ambos.

## Instalación
    git clone https://github.com/Josias45-crypto/TerminalChat.git
    cd TerminalChat
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Uso
Desde la carpeta del proyecto, con el entorno activo:
    ./chat.sh

### (Opcional) Abrir con un comando desde cualquier lugar
    mkdir -p ~/.local/bin
    ln -sf "$(pwd)/chat.sh" ~/.local/bin/terminalchat
Luego, en una terminal nueva:
    terminalchat

## Modelos locales con Ollama (opcional)
Solo si quieres correr modelos en tu propia máquina, sin internet y sin que
tus datos salgan.

1. Instalar Ollama (Linux):
       curl -fsSL https://ollama.com/install.sh | sh
2. Iniciar el servicio (si no arrancó solo):
       ollama serve
3. Descargar un modelo, por ejemplo:
       ollama pull gemma3:4b

El modelo aparecerá solo en el menú de la app, marcado con el icono de candado.
Para ver modelos disponibles: https://ollama.com/library

## Modelos de nube
En el menú, panel derecho: escribe el proveedor (ej. `openrouter`), el modelo
y tu API key, y pulsa "Guardar modelo". Si es un proveedor nuevo, agrega su
`base_url`. Queda guardado para la próxima vez.

Proveedores ya incluidos de fábrica: `ollama`, `openrouter`, `groq`.

## Dónde se guarda qué
- Personalidades: carpeta `personalidades/` del proyecto (no se sube a GitHub).
- API keys y config: `~/.config/terminalchat/config.json` (permisos 600).

## Estructura
- `app/providers.py` — conector único a los modelos (streaming).
- `app/storage.py` — guarda personalidades y config/API keys.
- `app/ui.py` — interfaz del chat.
- `app/menu.py` — menú de inicio para elegir modelo.
- `app/main.py` — arranque.

## Novedades
- Recuerda y carga sola la última personalidad usada al abrir el chat.
- Etiquetas para los modelos de nube (ej. "sin restricción", "profesor"),
  visibles en la lista del menú.
- Al volver a agregar un modelo con otra etiqueta, se actualiza su etiqueta.
- Botón para borrar modelos de nube desde el menú de inicio.

## Uso en el celular (Android con Termux)
Se ejecuta dentro de un Ubuntu sobre Termux.

1. Instala **Termux** (desde F-Droid, no de Play Store).
2. Instala Ubuntu dentro de Termux:
       pkg update && pkg install proot-distro
       proot-distro install ubuntu
       proot-distro login ubuntu
3. Dentro de Ubuntu, instala lo necesario y clona:
       apt update && apt install -y git python3 python3-venv
       git clone https://github.com/Josias45-crypto/TerminalChat.git
       cd TerminalChat
       python3 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt
4. Ábrelo:
       python -m app.main

### Notas para móvil
- La pantalla se adapta sola: en pantallas angostas el panel de personalidad
  se oculta y el chat ocupa todo el ancho.
- Pulsa **Ctrl+E** para abrir/cerrar el panel de personalidad (a pantalla
  completa en el móvil).
- Para copiar texto: mantén pulsado para seleccionar, o usa **Ctrl+Y** para
  copiar la última respuesta.
- Ollama (modelos locales) normalmente no corre en el celular; usa modelos de
  nube (OpenRouter, etc.).

## Voz (conversación hablada)
La app puede hablarte (TTS con Piper) y escucharte (STT con faster-whisper),
todo offline. Por ahora en la laptop (Linux con audio).

### Requisitos de voz
- Audio del sistema: `aplay` y `arecord` (vienen en `alsa-utils`):
      sudo apt install alsa-utils
- Las librerías ya están en requirements.txt (piper-tts y faster-whisper):
      pip install -r requirements.txt

### Descargar las voces
Las voces no se suben a GitHub; descárgalas en la carpeta `voces/`:

    mkdir -p voces
    # Voz masculina (es_ES-davefx)
    wget -O voces/es_ES-davefx-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx
    wget -O voces/es_ES-davefx-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json
    # Voz femenina (es_MX-claude)
    wget -O voces/es_MX-claude-high.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high/es_MX-claude-high.onnx
    wget -O voces/es_MX-claude-high.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high/es_MX-claude-high.onnx.json

La primera vez que uses el micrófono, faster-whisper descarga solo el modelo
`base` (~140 MB).

### Cómo funciona
- La respuesta siempre se escribe en el chat; si la voz está activa, además la
  lee en alto, frase por frase, mientras se escribe.
- El cuadro de texto nunca se bloquea: puedes escribir o enviar aunque la IA
  siga respondiendo o hablando.

## Atajos
- Enter: enviar · Shift+Enter o Ctrl+J: salto de línea
- Ctrl+R: hablar (pulsas, hablas, pulsas otra vez para enviar)
- Ctrl+B: activar/desactivar la voz de respuesta
- Ctrl+G: cambiar voz hombre/mujer
- Ctrl+E: mostrar/ocultar el panel de personalidad
- Ctrl+M: cambiar de modelo sin salir
- Ctrl+L: limpiar el chat
- Ctrl+Q: salir

### Más voces (opcional)
Voces fluidas adicionales en español:

    # Hombre - Ald (México)
    wget -O voces/es_MX-ald-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx
    wget -O voces/es_MX-ald-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx.json
    # Mujer - Sharvard (España)
    wget -O voces/es_ES-sharvard-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx
    wget -O voces/es_ES-sharvard-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx.json

Con varias voces descargadas, **Ctrl+G** abre un selector para elegir entre
todas (hombres y mujeres). La elección queda guardada.
