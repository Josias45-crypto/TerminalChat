#!/usr/bin/env bash
# Lanzador de TerminalChat: activa el entorno y abre la app.
cd "$(dirname "$(readlink -f "$0")")"
source .venv/bin/activate
python -m app.main
