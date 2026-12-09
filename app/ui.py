"""Interfaz de chat estilo hacker con panel lateral de personalidad."""
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Footer, Input, Label, Markdown, Select, Static, TextArea

from app import storage
from app.providers import chat_stream


class Mensaje(Static):
    """Burbuja de lo que escribe el usuario."""


class ChatApp(App):
    CSS_PATH = "tema.tcss"
    BINDINGS = [
        ("ctrl+l", "limpiar", "Limpiar chat"),
        ("ctrl+s", "guardar", "Guardar personalidad"),
        ("ctrl+q", "quit", "Salir"),
    ]

    def __init__(self, proveedor, modelo, base_url, api_key=None, local=True):
        super().__init__()
        self.proveedor = proveedor
        self.modelo = modelo
        self.base_url = base_url
        self.api_key = api_key
        self.local = local
        self.historial = []          # solo en memoria: se borra al cerrar
        self.personalidades = {}

    # ---------- Diseño de la pantalla ----------
    def compose(self) -> ComposeResult:
        modo = "🔒 LOCAL" if self.local else "☁ NUBE"
        yield Static(f" TerminalChat │ {self.proveedor}:{self.modelo} │ {modo}", id="barra")
        with Horizontal(id="cuerpo"):
            with Vertical(id="zona-chat"):
                yield VerticalScroll(id="chat")
                yield Input(placeholder="> escribe y presiona Enter...", id="entrada")
            with Vertical(id="panel"):
                yield Label("PERSONALIDAD")
                yield Select([], id="selector", prompt="(elige una)")
                yield Input(placeholder="nombre", id="nombre")
                yield Label("Cómo es:")
                yield TextArea(id="personalidad")
                yield Label("Reglas:")
                yield TextArea(id="reglas")
                with Horizontal(id="botones"):
                    yield Button("Guardar", id="btn-guardar")
                    yield Button("Nueva", id="btn-nueva")
                    yield Button("Borrar", id="btn-borrar")
        yield Footer()

    def on_mount(self):
        self.recargar_personalidades()
        self.query_one("#entrada").focus()

    # ---------- Personalidades ----------
    def recargar_personalidades(self, elegir=None):
        self.personalidades = {p["nombre"]: p for p in storage.listar_personalidades()}
        selector = self.query_one("#selector", Select)
        selector.set_options([(n, n) for n in self.personalidades])
        if elegir in self.personalidades:
            selector.value = elegir

    def on_select_changed(self, evento: Select.Changed):
        p = self.personalidades.get(evento.value)
        if p:
            self.query_one("#nombre", Input).value = p["nombre"]
            self.query_one("#personalidad", TextArea).text = p["personalidad"]
            self.query_one("#reglas", TextArea).text = p["reglas"]

    def on_button_pressed(self, evento: Button.Pressed):
        {"btn-guardar": self.action_guardar,
         "btn-nueva": self.nueva,
         "btn-borrar": self.borrar}[evento.button.id]()

    def action_guardar(self):
        nombre = self.query_one("#nombre", Input).value.strip()
        if not nombre:
            self.notify("Ponle un nombre primero", severity="warning")
            return
        storage.guardar_personalidad(
            nombre,
            self.query_one("#personalidad", TextArea).text,
            self.query_one("#reglas", TextArea).text,
        )
        self.recargar_personalidades(elegir=nombre)
        self.notify(f"'{nombre}' guardada")

    def nueva(self):
        self.query_one("#selector", Select).clear()
        self.query_one("#nombre", Input).value = ""
        self.query_one("#personalidad", TextArea).text = ""
        self.query_one("#reglas", TextArea).text = ""
        self.query_one("#nombre", Input).focus()

    def borrar(self):
        nombre = self.query_one("#nombre", Input).value.strip()
        if nombre in self.personalidades:
            storage.borrar_personalidad(nombre)
            self.nueva()
            self.recargar_personalidades()
            self.notify(f"'{nombre}' borrada")

    # ---------- Chat ----------
    def agregar_tu(self, texto):
        m = Mensaje(texto, classes="tu", markup=False)
        m.border_title = "TÚ"
        self._montar(m)

    def agregar_ia(self):
        m = Markdown("", classes="ia")
        m.border_title = self.modelo
        self._montar(m)
        return m

    def _montar(self, widget):
        chat = self.query_one("#chat", VerticalScroll)
        chat.mount(widget)
        chat.scroll_end(animate=False)

    def on_input_submitted(self, evento: Input.Submitted):
        if evento.input.id != "entrada" or not evento.value.strip():
            return
        texto = evento.value.strip()
        evento.input.value = ""
        evento.input.disabled = True     # bloquea mientras responde
        self.agregar_tu(texto)
        self.historial.append({"role": "user", "content": texto})

        # La personalidad se lee EN VIVO del panel (aunque no esté guardada)
        sistema = storage.prompt_sistema({
            "personalidad": self.query_one("#personalidad", TextArea).text,
            "reglas": self.query_one("#reglas", TextArea).text,
        })
        mensajes = ([{"role": "system", "content": sistema}] if sistema else []) + self.historial
        burbuja = self.agregar_ia()
        self.responder(burbuja, mensajes)

    @work(thread=True)
    def responder(self, burbuja, mensajes):
        texto = ""
        try:
            for trozo in chat_stream(self.base_url, self.modelo, mensajes, self.api_key):
                texto += trozo
                self.call_from_thread(burbuja.update, texto)
                self.call_from_thread(self.query_one("#chat").scroll_end, animate=False)
            self.historial.append({"role": "assistant", "content": texto})
        except Exception as e:
            self.call_from_thread(burbuja.update, f"**[ERROR]** {e}")
            self.historial.pop()         # quita el mensaje que falló
        self.call_from_thread(self.desbloquear)

    def desbloquear(self):
        entrada = self.query_one("#entrada", Input)
        entrada.disabled = False
        entrada.focus()

    def action_limpiar(self):
        self.historial.clear()
        self.query_one("#chat").remove_children()
