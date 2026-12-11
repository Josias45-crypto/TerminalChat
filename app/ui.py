"""Interfaz de chat estilo hacker con panel lateral de personalidad."""
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (Button, Footer, Input, Label, Markdown, OptionList,
                             Select, Static, TextArea)
from textual.widgets.option_list import Option

from app import storage, temas, voz
from app.providers import chat_stream, modelos_disponibles


class Mensaje(Static):
    """Burbuja de lo que escribe el usuario."""


class EntradaChat(TextArea):
    """Cuadro de mensaje multilínea: Enter envía, Shift+Enter o Ctrl+J salta línea."""

    def on_key(self, event):
        if event.key == "enter":
            event.prevent_default()
            event.stop()
            self.app.enviar_desde_entrada()
        elif event.key in ("shift+enter", "ctrl+j"):
            event.prevent_default()
            event.stop()
            self.insert("\n")


class SelectorLista(ModalScreen):
    """Ventana flotante genérica: elige un elemento de una lista de (etiqueta, dato)."""

    def __init__(self, titulo, elementos):
        super().__init__()
        self.titulo = titulo
        self.elementos = elementos  # [(etiqueta, dato), ...]

    def compose(self) -> ComposeResult:
        with Vertical(id="modal"):
            yield Label(self.titulo)
            yield OptionList(id="modal-lista")
            yield Button("Cancelar", id="modal-cancelar")

    def on_mount(self):
        lista = self.query_one("#modal-lista", OptionList)
        for etiqueta, _ in self.elementos:
            lista.add_option(Option(etiqueta))
        if self.elementos:
            lista.highlighted = 0
        lista.focus()

    def on_option_list_option_selected(self, evento):
        evento.stop()
        self.dismiss(self.elementos[evento.option_index][1])

    def on_button_pressed(self, evento):
        evento.stop()
        self.dismiss(None)

    def key_escape(self):
        self.dismiss(None)


class ChatApp(App):
    CSS_PATH = "tema.tcss"
    BINDINGS = [
        Binding("ctrl+e", "toggle_panel", "Personalidad", priority=True),
        ("ctrl+r", "grabar", "Hablar"),
        ("ctrl+b", "toggle_voz", "Voz on/off"),
        ("ctrl+g", "cambiar_voz", "Elegir voz"),
        ("ctrl+m", "cambiar_modelo", "Cambiar modelo"),
        ("ctrl+l", "limpiar", "Limpiar chat"),
        ("ctrl+q", "quit", "Salir"),
    ]

    def __init__(self, proveedor, modelo, base_url, api_key=None, local=True):
        super().__init__()
        self.proveedor = proveedor
        self.modelo = modelo
        self.base_url = base_url
        self.api_key = api_key
        self.local = local
        self.historial = []
        self.personalidades = {}
        self.grabando = False
        self.voz_activa = False
        self.voz_clave = "davefx"

    def compose(self) -> ComposeResult:
        yield Static(self._barra_texto(), id="barra")
        with Horizontal(id="cuerpo"):
            with Vertical(id="zona-chat"):
                yield VerticalScroll(id="chat")
                yield EntradaChat(id="entrada")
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
        voz_txt = f"🔊{self.voz_clave}" if self.voz_activa else "🔇"
        return f" TerminalChat │ {self.proveedor}:{self.modelo} │ {modo} │ {voz_txt}"

    def on_mount(self):
        temas.aplicar(self)
        cfg = storage.cargar_config()
        self.voz_activa = cfg.get("voz_activa", False)
        self.voz_clave = cfg.get("voz", "davefx")
        self.recargar_personalidades(elegir=cfg.get("ultima_personalidad"))
        if cfg.get("panel_oculto", False):
            self.query_one("#panel").add_class("oculto")
        entrada = self.query_one("#entrada", EntradaChat)
        entrada.border_title = "Enter envía · Shift+Enter o Ctrl+J salta línea"
        entrada.focus()
        self.query_one("#barra", Static).update(self._barra_texto())

    def action_toggle_panel(self):
        panel = self.query_one("#panel")
        panel.toggle_class("oculto")
        storage.guardar_panel(panel.has_class("oculto"))

    # ---------- Voz ----------
    def action_grabar(self):
        if not self.grabando:
            voz.iniciar_grabacion()
            self.grabando = True
            self.notify("🎤 Grabando... Ctrl+R para enviar")
        else:
            self.grabando = False
            self.notify("Transcribiendo...")
            self._transcribir()

    @work(thread=True)
    def _transcribir(self):
        texto = voz.parar_y_transcribir()
        if texto:
            self.call_from_thread(self._poner_y_enviar, texto)
        else:
            self.call_from_thread(self.notify, "No se entendió", severity="warning")

    def _poner_y_enviar(self, texto):
        entrada = self.query_one("#entrada", EntradaChat)
        entrada.text = texto
        self.enviar_desde_entrada()

    def action_toggle_voz(self):
        self.voz_activa = not self.voz_activa
        storage.guardar_voz(activa=self.voz_activa)
        self.query_one("#barra", Static).update(self._barra_texto())
        self.notify("Voz activada" if self.voz_activa else "Voz desactivada")

    def action_cambiar_voz(self):
        voces = voz.voces_disponibles()
        if not voces:
            self.notify("No hay voces descargadas", severity="warning")
            return
        elementos = [(v["etiqueta"], v["clave"]) for v in voces]
        self.push_screen(SelectorLista("Elige una voz (Esc cancela)", elementos),
                         self._voz_elegida)

    def _voz_elegida(self, clave):
        if not clave:
            return
        self.voz_clave = clave
        storage.guardar_voz(clave=clave)
        self.query_one("#barra", Static).update(self._barra_texto())
        self.notify(f"Voz: {clave}")

    # ---------- Cambiar modelo ----------
    def action_cambiar_modelo(self):
        entradas = modelos_disponibles(storage.cargar_config())
        if not entradas:
            self.notify("No hay modelos disponibles", severity="warning")
            return
        elementos = []
        for e in entradas:
            icono = "🔒" if e["local"] else "☁"
            etq = f"{icono} {e['proveedor']} : {e['modelo']}"
            if e["etiqueta"]:
                etq += f"  「{e['etiqueta']}」"
            elementos.append((etq, e))
        self.push_screen(SelectorLista("Cambiar modelo (Esc cancela)", elementos),
                         self._modelo_elegido)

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

    def enviar_desde_entrada(self):
        entrada = self.query_one("#entrada", EntradaChat)
        texto = entrada.text.strip()
        if not texto:
            return
        entrada.text = ""
        self.agregar_tu(texto)
        self.historial.append({"role": "user", "content": texto})
        sistema = storage.prompt_sistema({
            "personalidad": self.query_one("#personalidad", TextArea).text,
            "reglas": self.query_one("#reglas", TextArea).text,
        })
        mensajes = ([{"role": "system", "content": sistema}] if sistema else []) + list(self.historial)
        burbuja = self.agregar_ia()
        self.responder(burbuja, mensajes, self.voz_activa, self.voz_clave)

    @work(thread=True)
    def responder(self, burbuja, mensajes, hablar_on, clave):
        texto = ""
        buffer_voz = ""
        try:
            for trozo in chat_stream(self.base_url, self.modelo, mensajes, self.api_key):
                texto += trozo
                self.call_from_thread(burbuja.update, texto)
                self.call_from_thread(self.query_one("#chat").scroll_end, animate=False)
                if hablar_on:
                    buffer_voz += trozo
                    frases, buffer_voz = voz.extraer_frases(buffer_voz)
                    for f in frases:
                        voz.encolar(f, clave)
            if hablar_on and buffer_voz.strip():
                voz.encolar(buffer_voz, clave)
            self.historial.append({"role": "assistant", "content": texto})
        except Exception as e:
            self.call_from_thread(burbuja.update, f"**[ERROR]** {e}")
            self.historial.pop()

    def action_limpiar(self):
        self.historial.clear()
        self.query_one("#chat").remove_children()
