"""Backend web de Black-Chat (FastAPI)."""
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import iterate_in_threadpool

from backend.core import storage
from backend.core.providers import chat_stream, proveedores

app = FastAPI(title="Black-Chat")


@app.get("/api/health")
def health():
    return {"ok": True, "app": "Black-Chat"}


@app.post("/api/chat")
async def chat(req: Request):
    datos = await req.json()
    mensaje = datos.get("mensaje", "").strip()

    cfg = storage.cargar_config()
    provs = proveedores(cfg)
    nube = cfg.get("modelos_nube", [])
    if not mensaje or not nube:
        return {"error": "Falta mensaje o no hay modelos de nube configurados"}

    item = nube[0]                      # por ahora: el primer modelo de nube
    prov = item["proveedor"]
    base_url = provs[prov]["base_url"]
    api_key = cfg["api_keys"].get(prov)
    modelo = item["modelo"]
    mensajes = [{"role": "user", "content": mensaje}]

    async def generar():
        sincrono = chat_stream(base_url, modelo, mensajes, api_key)
        async for trozo in iterate_in_threadpool(sincrono):
            yield trozo

    return StreamingResponse(generar(), media_type="text/plain")


# El frontend (web) se sirve desde la carpeta frontend/
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
