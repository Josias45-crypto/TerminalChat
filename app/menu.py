"""Menú de inicio: elige el modelo (local o nube) y entra al chat."""
from app import storage, temas
from app.providers import modelos_ollama, ollama_activo, proveedores

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Footer, Input, Label, OptionList, Static
from textual.widgets.option_list import Option


class MenuApp(App):
    CSS_PATH = "tema.tcss"
    BINDINGS = [("ctrl+q", "quit", "Salir")]

    def __init__(self):
        super().__init__()
        self.entradas = []

    def compose(self) -> ComposeResult:
        yield Static(" TerminalChat │ MENÚ DE INICIO", id="barra")
        with Horizontal(id="cuerpo"):
            with Vertical(id="zona-chat"):
                yield Label("MODELOS DISPONIBLES (clic = seleccionar/editar)")
                yield OptionList(id="modelos")
                with Horizontal(id="menu-botones"):
                    yield Button("Entrar al chat", id="btn-entrar")
                    yield Button("Borrar modelo", id="btn-del")
            with Vertical(id="panel"):
                yield Label("AGREGAR / EDITAR MODELO DE NUBE")
                yield Input(placeholder="proveedor (ej: openrouter)", id="prov")
                yield Input(placeholder="base_url (vacío si ya existe)", id="url")
                yield Input(placeholder="modelo", id="mod")
                yield Input(placeholder="etiqueta (ej: sin restricción)", id="etiqueta")
                yield Input(placeholder="API key", password=True, id="key")
                with Horizontal(id="menu-botones2"):
                    yield Button("Guardar modelo", id="btn-add")
                    yield Button("Limpiar", id="btn-limpiar")
        yield Footer()

    def on_mount(self):
        temas.aplicar(self)
        self.recargar()

    def recargar(self):
        cfg = storage.cargar_config()
        provs = proveedores(cfg)
        self.entradas = []
        if ollama_activo():
            for m in modelos_ollama():
                self.entradas.append({
                    "proveedor": "ollama", "modelo": m, "local": True,
                    "base_url": provs["ollama"]["base_url"], "api_key": None,
                    "etiqueta": ""})
        for item in cfg["modelos_nube"]:
            prov = item["proveedor"]
            if prov not in provs:
                continue
            self.entradas.append({
                "proveedor": prov, "modelo": item["modelo"],
                "local": provs[prov]["local"], "base_url": provs[prov]["base_url"],
                "api_key": cfg["api_keys"].get(prov),
                "etiqueta": item.get("etiqueta", "")})
        lista = self.query_one("#modelos", OptionList)
        lista.clear_options()
        for e in self.entradas:
            icono = "🔒" if e["local"] else "☁"
            texto = f"{icono} {e['proveedor']} : {e['modelo']}"
            if e["etiqueta"]:
                texto += f"  「{e['etiqueta']}」"
            lista.add_option(Option(texto))
        if self.entradas:
            lista.highlighted = 0

    def on_button_pressed(self, evento):
        acciones = {"btn-entrar": self.entrar, "btn-add": self.agregar,
                    "btn-del": self.borrar, "btn-limpiar": self.limpiar}
        acciones[evento.button.id]()

    def on_option_list_option_selected(self, evento):
        # Clic / Enter sobre un modelo = seleccionar para editar (NO entra al chat)
        e = self.entradas[evento.option_index]
        if e["local"]:
            self.notify("Modelo local (Ollama), no editable aquí", severity="warning")
            return
        self.query_one("#prov", Input).value = e["proveedor"]
        self.query_one("#url", Input).value = ""
        self.query_one("#mod", Input).value = e["modelo"]
        self.query_one("#etiqueta", Input).value = e["etiqueta"]
        self.query_one("#key", Input).value = ""
        self.notify(f"Editando '{e['modelo']}' — cambia y pulsa Guardar")

    def _seleccionado(self):
        idx = self.query_one("#modelos", OptionList).highlighted
        if idx is None:
            return None
        return self.entradas[idx]

    def entrar(self):
        e = self._seleccionado()
        if e is None:
            self.notify("No hay modelo seleccionado", severity="warning")
            return
        self.exit(e)

    def borrar(self):
        e = self._seleccionado()
        if e is None:
            self.notify("No hay modelo seleccionado", severity="warning")
            return
        if e["local"]:
            self.notify("Los modelos locales se gestionan desde Ollama", severity="warning")
            return
        storage.borrar_modelo_nube(e["proveedor"], e["modelo"])
        self.notify(f"'{e['modelo']}' borrado")
        self.recargar()

    def limpiar(self):
        for campo in ("prov", "url", "mod", "etiqueta", "key"):
            self.query_one(f"#{campo}", Input).value = ""

    def agregar(self):
        prov = self.query_one("#prov", Input).value.strip()
        url = self.query_one("#url", Input).value.strip()
        mod = self.query_one("#mod", Input).value.strip()
        etiqueta = self.query_one("#etiqueta", Input).value.strip()
        key = self.query_one("#key", Input).value.strip()
        if not prov or not mod:
            self.notify("Faltan proveedor y modelo", severity="warning")
            return
        if url:
            storage.agregar_proveedor(prov, url, local=False)
        if key:
            storage.guardar_api_key(prov, key)
        storage.agregar_modelo_nube(prov, mod, etiqueta)
        self.limpiar()
        self.notify(f"Modelo '{mod}' guardado")
        self.recargar()
