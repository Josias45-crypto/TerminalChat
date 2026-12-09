"""Punto de entrada de TerminalChat: menú de inicio y luego el chat."""
from app.menu import MenuApp
from app.ui import ChatApp


def main():
    eleccion = MenuApp().run()
    if not eleccion:          # salió del menú sin elegir
        return
    ChatApp(
        eleccion["proveedor"], eleccion["modelo"], eleccion["base_url"],
        api_key=eleccion["api_key"], local=eleccion["local"],
    ).run()


if __name__ == "__main__":
    main()
