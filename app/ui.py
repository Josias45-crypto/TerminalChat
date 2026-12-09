"""Interfaz de chat estilo hacker con panel lateral de personalidad."""
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (Button, Footer, Input, Label, Markdown, OptionList,
                             Select, Static, TextArea)
from textual.widgets.option_list import Option

from app import storage, temas
from app.providers import chat_stream, modelos_disponibles


class Mensaje(Static):
    """Burbuja de lo que escribe el usuario."""


class SelectorModelo(ModalScreen):
    """Ventana flotante para cambiar de modelo sin salir del chat."""

    def __init__(self, entradas):
        super().__init__()
        self.entradas = entradas

    def compose(self) -> ComposeResult:
        with Vertical(id="modal"):
            yield Label("Cambiar modelo (Enter elige, Esc cancela)")
            yield OptionList(id="modal-lista")
            yield Button("Cancelar", id="modal-cancelar")

    def on_mount(self):
        lista = self.query_one("#modal-lista", OptionList)
        for e in self.entradas:
            icono = "🔒" if e["local"] else "☁"
            texto = f"{icono} {e['proveedor']} : {e['modelo']}"
            if e["etiqueta"]:
                texto += f"  「{e['etiqueta']}」"
            lista.add_option(Option(texto))
        if self.entradas:
            lista.highlighted = 0
        lista.focus()

    def on_option_list_option_selected(self, evento):
        evento.stop()
        self.dismiss(self.entradas[evento.option_index])

    def on_button_pressed(self, evento):
        evento.stop()
        self.dismiss(None)

    def key_escape(self):
        self.dismiss(None)


class ChatApp(App):
    CSS_PATH = "tema.tcss"
    BINDINGS = [
        ("ctrl+m", "cambiar_modelo", "Cambiar modelo"),
        ("ctrl+e", "toggle_panel", "Panel"),
        ("ctrl+y", "copiar", "Copiar respuesta"),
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
        self.movil = False
        self.historial = []
        self.personalidades = {}

    def compose(self) -> ComposeResult:
        yield Static(self._barra_texto(), id="barra")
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

    def _barra_texto(self):
        modo = "🔒 LOCAL" if self.local else "☁ NUBE"
        return f" TerminalChat │ {self.proveedor}:{self.modelo} │ {modo}"

    def on_mount(self):
        temas.aplicar(self)
        ultima = storage.cargar_config().get("ultima_personalidad")
        self.recargar_personalidades(elegir=ultima)
        if self.size.width and self.size.width < 70:
            self.query_one("#panel").add_class("oculto")
        self.query_one("#entrada").focus()

    # ---------- Adaptar a móvil ----------
    def on_resize(self, event):
        self.movil = event.size.width < 70
        try:
            self._ajustar_layout()
        except Exception:
            pass

    def _ajustar_layout(self):
        panel = self.query_one("#panel")
        zona = self.query_one("#zona-chat")
        if self.movil:
            panel.styles.width = "1fr"
            zona.display = panel.has_class("oculto")
        else:
            panel.styles.width = 38
            zona.display = True

    def action_toggle_panel(self):
        self.query_one("#panel").toggle_class("oculto")
        self._ajustar_layout()

    # ---------- Copiar ----------
    def action_copiar(self):
        for m in reversed(self.historial):
            if m["role"] == "assistant":
                self.copy_to_clipboard(m["content"])
                self.notify("Última respuesta copiada")
                return
        self.notify("Nada que copiar", severity="warning")

    # ---------- Cambiar modelo ----------
    def action_cambiar_modelo(self):
        entradas = modelos_disponibles(storage.cargar_config())
        if not entradas:
            self.notify("No hay modelos disponibles", severity="warning")
            return
        self.push_screen(SelectorModelo(entradas), self._modelo_elegido)

    def _modelo_elegido(self, e):
        if not e:
            return
        self.proveedor = e["proveedor"]
        self.modelo = e["modelo"]
        self.base_url = e["base_url"]
        self.api_key = e["api_key"]
        self.local = e["local"]
        self.query_one("#barra", Static).update(self._barra_texto())
        self.notify(f"Modelo: {self.modelo}")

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
            storage.guardar_ultima(evento.value)

    def on_button_pressed(self, evento: Button.Pressed):
        accion = {"btn-guardar": self.action_guardar,
                  "btn-nueva": self.nueva,
                  "btn-borrar": self.borrar}.get(evento.button.id)
        if accion:
            accion()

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
        evento.input.disabled = True
        self.agregar_tu(texto)
        self.historial.append({"role": "user", "content": texto})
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
            self.historial.pop()
        self.call_from_thread(self.desbloquear)

    def desbloquear(self):
        entrada = self.query_one("#entrada", Input)
        entrada.disabled = False
        entrada.focus()

    def action_limpiar(self):
        self.historial.clear()
        self.query_one("#chat").remove_children()
