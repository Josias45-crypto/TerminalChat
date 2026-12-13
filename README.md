# Black-Chat

Chat de IA **web y local**: un servidor FastAPI en tu máquina y una interfaz
en el navegador con estética de terminal *cyber*. La app no añade filtros ni
restricciones propias: lo que el modelo responda depende solo del modelo y del
proveedor que elijas. Funciona con modelos locales (Ollama) y de nube
(OpenRouter, Groq o cualquier proveedor compatible con la API de OpenAI).

> El repositorio se llama `TerminalChat` porque empezó como una app de terminal
> (Textual). Esa versión ya no está en el código; ahora todo es web.

## Características

- **Historial de chats**: crear, abrir y borrar conversaciones. Se guardan en
  SQLite (`blackchat.db`) y el título sale del primer mensaje.
- **Personalidades**: crear, editar y borrar desde el panel ⚙. Cada una es un
  *prompt de sistema* que se envía con la conversación. Trae dos por defecto:
  **El Arquitecto** y **Zero** (ver [Personalidades por defecto](#personalidades-por-defecto)).
- **Modelos locales y de nube con un conector único** (`backend/core/providers.py`):
  - Ollama: si está corriendo en `localhost:11434`, sus modelos aparecen solos (🔒).
  - Nube: OpenRouter y Groq vienen de fábrica (☁); puedes añadir más proveedores.
  - Gestión de modelos de nube desde la web: opción **⚙ Gestionar modelos…**
    al final del selector MODEL (añadir, editar, borrar).
- **Cada chat recuerda su modelo y su personalidad**: puedes cambiarlos a mitad
  de la charla; al reabrir el chat, MODEL y PERSONA vuelven a lo que tenía. La
  lista de chats muestra `modelo · persona` bajo cada título.
- **Respuestas en streaming** con **Markdown** (bloques de código, listas…),
  botón para copiar cada bloque de código y otro para copiar la respuesta entera.
- **Voz**:
  - TTS con **Piper**, offline: narra la respuesta **frase por frase mientras
    se escribe**. Voces: *Hombre · España*, *Mujer · España* y *Robot · Hacker*
    (voz de hombre con modulación metálica).
  - STT con **faster-whisper** (modelo `base`, español, en CPU): botón 🎤 para
    dictar, o 🎵 para adjuntar una nota de voz / archivo de audio (ogg, opus,
    mp3, m4a, wav…) o arrastrarlo a la barra. El texto se pone en la caja.
- **Imágenes** (📎): se adjuntan a modelos con visión (p. ej. Qwen2.5-VL). Se
  reducen a 1024 px como máximo antes de enviarlas. Si el modelo no admite
  imágenes, la app lo avisa.
- **Entrada multilínea**: Enter envía, Shift+Enter salta de línea y la caja
  crece sola.
- **13 temas de color**: Cyber azul (el original), Matrix, Ámbar, Azul hielo,
  Rojo alerta, Kali, Synthwave, Rosa neón, Terminal gris, Nord, Claro,
  Solarized claro y Papel / estudio. La lluvia de letras del fondo toma el
  color del tema y tiene un interruptor ❚❚/▶ para dejarla **animada o quieta**
  (Papel / estudio usa fondo liso). Tema y movimiento se recuerdan.
- **Adaptable a móvil**: en pantallas estrechas los chats van en un panel
  lateral (botón ☰) y el selector de tema se muda ahí.

## Stack y requisitos

| Pieza | Uso |
|---|---|
| Python **3.11** (3.10 o superior) | backend |
| FastAPI + Uvicorn | servidor web y API |
| SQLAlchemy (SQLite) | chats, mensajes y personalidades |
| httpx | conexión en streaming con los modelos |
| python-multipart | subida de audio a `/api/stt` |
| piper-tts | voz (TTS), usa los `.onnx` de `voces/` |
| faster-whisper | dictado (STT) |
| numpy | efecto de la voz robot |
| HTML + CSS + JavaScript sin framework | interfaz (`frontend/`) |

Todo está en `requirements.txt`. Además:

- **Ollama** (opcional), solo si quieres modelos locales.
- **Voces de Piper**: archivos `.onnx` + `.onnx.json` en la carpeta `voces/`
  (no se suben a GitHub; ver abajo).
- El navegador carga desde internet **marked** y **DOMPurify** (Markdown) y las
  fuentes de Google Fonts. Sin conexión, el chat funciona pero las respuestas
  se ven como texto plano.

## Instalación

```bash
git clone https://github.com/Josias45-crypto/TerminalChat.git
cd TerminalChat
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Voces de Piper

```bash
mkdir -p voces
# Hombre · España (también la usa la voz Robot)
wget -O voces/es_ES-davefx-medium.onnx      https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx
wget -O voces/es_ES-davefx-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json
# Mujer · España
wget -O voces/es_ES-sharvard-medium.onnx      https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx
wget -O voces/es_ES-sharvard-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx.json
```

En el selector de voz solo aparecen las voces cuyo `.onnx` existe. La primera
vez que dictes, faster-whisper descarga el modelo `base` (~140 MB).

### Modelos locales con Ollama (opcional)

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma3:4b      # o el modelo que quieras
```

Con Ollama corriendo, sus modelos aparecen solos en MODEL marcados con 🔒.

## Ejecución

Desde la **raíz del proyecto** (el servidor sirve la carpeta `frontend/` con
ruta relativa):

```bash
source .venv/bin/activate
uvicorn backend.main:app            # añade --reload mientras desarrollas
```

Abre **http://localhost:8000**.

> No hay usuarios ni contraseña, y las API keys se usan desde el servidor.
> Por eso Uvicorn escucha solo en `127.0.0.1`. No lo arranques con
> `--host 0.0.0.0` en una red en la que no confíes.

## Configuración

### `~/.config/terminalchat/config.json`

Se crea solo la primera vez (permisos `600`, escritura atómica). Las claves
que usa la app web:

```json
{
  "api_keys": {
    "openrouter": "sk-or-...",
    "groq": "gsk_..."
  },
  "modelos_nube": [
    { "proveedor": "openrouter", "modelo": "qwen/qwen2.5-vl-72b-instruct", "etiqueta": "visión" },
    { "proveedor": "groq", "modelo": "llama-3.3-70b-versatile", "etiqueta": "rápido" }
  ],
  "proveedores_extra": {
    "miproveedor": { "base_url": "https://api.ejemplo.com/v1", "local": false }
  }
}
```

- **`api_keys`**: una por proveedor, con el mismo nombre que el proveedor. Se
  envía como `Authorization: Bearer …`. Ollama no la necesita.
- **`modelos_nube`**: los modelos de nube que salen en MODEL (☁). La
  `etiqueta` es opcional y se muestra entre paréntesis.
- **`proveedores_extra`**: proveedores además de los de fábrica (`ollama`,
  `openrouter`, `groq`). Sirve cualquiera compatible con la API de OpenAI
  (`POST {base_url}/chat/completions` con `stream: true`).

También puede contener `predeterminado` y otras claves de la versión de
terminal; la web no las usa.

### Agregar un modelo de nube

- **Desde la web**: en MODEL elige **⚙ Gestionar modelos…** → proveedor,
  nombre exacto del modelo (como lo escribe el proveedor, p. ej.
  `deepseek/deepseek-chat` en OpenRouter) y etiqueta → **Añadir modelo**. El
  panel avisa si ese proveedor no tiene API key.
- **A mano**: añade un objeto a `modelos_nube` y recarga la página.

### Agregar un proveedor nuevo o una API key

Por ahora no hay pantalla para esto: edita `config.json`, añade el proveedor
en `proveedores_extra` y su key en `api_keys`, y recarga la página (el
servidor relee el archivo en cada petición). Desde ese momento aparece en el
panel de modelos.

### Otras variables

- **`DATABASE_URL`**: otra base de datos para SQLAlchemy. Por defecto,
  `sqlite:///<proyecto>/blackchat.db`. Para Postgres hay que instalar además
  su driver (p. ej. `psycopg`).

## Uso

- **☰** abre la lista de chats. **Nuevo canal** (o la tecla **N**) crea un
  chat con el modelo y la personalidad seleccionados.
- **MODEL / PERSONA**: si los cambias dentro de un chat, quedan guardados en
  ese chat.
- **⚙** abre el panel de personalidades: **＋ Nueva**, **Guardar
  configuración**, **Eliminar**. Si cambias de PERSONA con el panel abierto,
  se carga esa para editarla.
- **Barra de escritura**: 🎤 dictar · 🔊/🔇 leer respuestas en voz alta ·
  selector de voz · 📎 imagen · 🎵 nota de voz.
- **TEMA** (cabecera, o panel lateral en móvil): color y ❚❚/▶ para el
  movimiento del fondo.

## Personalidades por defecto

El proyecto incluye dos personalidades, versionadas en
`backend/personalidades_base.json`:

- **El Arquitecto**: diseñador de personajes. Te entrevista (nombre, rol,
  rasgos, tono, límites…) y al final te entrega un *prompt de sistema* pulido,
  listo para pegar en una personalidad nueva.
- **Zero**: mentor de hacking ético con fin **educativo**. Enseña
  fundamentos, metodología de pentesting y herramientas, y propone retos tipo
  CTF, siempre sobre laboratorios legales (Hack The Box, TryHackMe, VulnHub) o
  sistemas propios o con autorización explícita. No ayuda a atacar sistemas
  ajenos ni a crear malware.

**Flujo recomendado**: el punto de partida es **El Arquitecto**. Con él diseñas
cualquier otra personalidad y la guardas desde el panel ⚙ (**＋ Nueva** →
pegar el prompt → **Guardar configuración**). Por eso viene **seleccionado por
defecto** la primera vez que abres la app (cuando el navegador aún no tiene
una PERSONA guardada); ya no se usa ningún otro personaje por defecto.

Cómo se cargan:

- Al arrancar, el backend crea en `blackchat.db` las que **no existan ya con
  ese nombre**. No duplica ni sobrescribe: si editas El Arquitecto o Zero, tus
  cambios se mantienen.
- Si borras una de las dos, vuelve a aparecer en el siguiente arranque. Para
  quitarla del todo, cámbiale el nombre en vez de borrarla, o elimínala de
  `backend/personalidades_base.json`.

## Dónde se guarda cada cosa

| Qué | Dónde |
|---|---|
| Chats, mensajes, personalidades, modelo/persona de cada chat | `blackchat.db` (raíz del proyecto, no se sube) |
| Personalidades por defecto (semilla) | `backend/personalidades_base.json` (sí se sube) |
| API keys, modelos de nube, proveedores | `~/.config/terminalchat/config.json` |
| Tema, movimiento del fondo, voz, último modelo y personalidad | `localStorage` del navegador |
| Voces de Piper | `voces/` (no se sube) |

Las imágenes no se guardan en el historial: el mensaje queda solo con su texto
(o `(imagen)` si no había texto).

## Estructura

```
backend/
  main.py           API (FastAPI) y archivos estáticos
  personalidades_base.json  El Arquitecto y Zero (se siembran al arrancar)
  core/
    providers.py    conector único compatible con OpenAI (streaming) + detección de Ollama
    storage.py      config.json: lectura, escritura atómica, modelos de nube
    db.py           modelos SQLAlchemy, migración de columnas y siembra de personalidades
    voz.py          TTS (Piper, voz robot) y STT (faster-whisper)
frontend/
  index.html        estructura de la interfaz
  style.css         diseño
  app.js            chats, mensajes, streaming, personalidades, modelo por chat
  voz.js            micrófono, lectura por frases, selector de voz
  imagenes.js       adjuntar imágenes
  audio.js          adjuntar notas de voz
  modelos.js        panel de modelos de nube
  temas.css/.js     temas e interruptor de movimiento del fondo
  cyber-bg.js       lluvia de letras (canvas)
```

## API

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/health` | estado del servidor |
| GET | `/api/modelos` | modelos disponibles (Ollama + nube) |
| GET | `/api/modelos_nube` | modelos de nube y proveedores (con si tienen key) |
| POST | `/api/modelos_nube` | añade `{proveedor, modelo, etiqueta}` |
| PUT | `/api/modelos_nube/{indice}` | edita un modelo |
| DELETE | `/api/modelos_nube/{indice}` | borra un modelo |
| GET | `/api/personalidades` | lista personalidades |
| POST | `/api/personalidades` | crea o edita `{id?, nombre, sistema}` |
| DELETE | `/api/personalidades/{pid}` | borra una personalidad |
| GET | `/api/chats` | lista chats (con proveedor, modelo, personalidad_id) |
| POST | `/api/chats` | crea un chat (opcional `{proveedor, modelo, personalidad_id}`) |
| GET | `/api/chats/{cid}` | chat con sus mensajes y su modelo/personalidad |
| PATCH | `/api/chats/{cid}` | cambia modelo/personalidad del chat |
| DELETE | `/api/chats/{cid}` | borra un chat |
| POST | `/api/chat` | envía un mensaje; responde en streaming (`text/plain`) |
| GET | `/api/voces` | voces instaladas |
| POST | `/api/tts` | `{texto, voz}` → audio WAV |
| POST | `/api/stt` | archivo de audio (`archivo`) → `{texto}` |

## Problemas comunes

- **No aparecen modelos 🔒**: Ollama no está corriendo (`ollama serve`) o no
  tiene modelos (`ollama pull …`).
- **"Error 401" en la respuesta**: falta la API key del proveedor o es
  incorrecta en `config.json`.
- **"Este modelo no puede ver imágenes"**: elige un modelo con visión.
- **El selector de voz está vacío**: faltan los `.onnx` en `voces/`.
- **`RuntimeError: Directory 'frontend' does not exist`** al arrancar: ejecuta
  Uvicorn desde la raíz del proyecto.

## Lanzador de escritorio (Linux)

Para abrir Black-Chat con un clic, sin usar la terminal:

1. Crea el script `~/.local/bin/blackchat.sh` (arranca uvicorn, abre la app en ventana propia y, al cerrarla, apaga el servidor para no gastar RAM) y márcalo como ejecutable.
2. Crea el lanzador `~/.local/share/applications/blackchat.desktop` apuntando a ese script; aparecerá en el menú de aplicaciones y puede anclarse al dock.
3. Copia el `.desktop` al Escritorio y márcalo como confiable (`gio set ... metadata::trusted true` + `chmod +x`).

**Uso:** clic en el ícono → se abre la app en su propia ventana. Al cerrar la ventana, el servidor `uvicorn` se detiene automáticamente. Si el servidor ya estaba corriendo manualmente, el lanzador no lo apaga.

> Nota: la primera vez, si el ícono del Escritorio aparece en gris, clic derecho → "Permitir ejecución / Allow Launching".
