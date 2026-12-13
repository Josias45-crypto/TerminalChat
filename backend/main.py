"""Backend web de Black-Chat (FastAPI)."""
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import iterate_in_threadpool

from backend.core import storage
from backend.core.db import Conversacion, Mensaje, SessionLocal, crear_tablas
from backend.core.providers import chat_stream, proveedores

app = FastAPI(title="Black-Chat")
crear_tablas()


@app.get("/api/health")
def health():
    return {"ok": True, "app": "Black-Chat"}


@app.get("/api/chats")
def listar_chats():
    ses = SessionLocal()
    convs = ses.query(Conversacion).order_by(Conversacion.id.desc()).all()
    datos = [{"id": c.id, "titulo": c.titulo} for c in convs]
    ses.close()
    return datos


@app.post("/api/chats")
def crear_chat():
    ses = SessionLocal()
    c = Conversacion()
    ses.add(c)
    ses.commit()
    r = {"id": c.id, "titulo": c.titulo}
    ses.close()
    return r


@app.get("/api/chats/{cid}")
def ver_chat(cid: int):
    ses = SessionLocal()
    c = ses.get(Conversacion, cid)
    if c is None:
        ses.close()
        return {"error": "No existe"}
    msgs = [{"rol": m.rol, "contenido": m.contenido} for m in c.mensajes]
    ses.close()
    return {"id": c.id, "titulo": c.titulo, "mensajes": msgs}


@app.delete("/api/chats/{cid}")
def borrar_chat(cid: int):
    ses = SessionLocal()
    c = ses.get(Conversacion, cid)
    if c:
        ses.delete(c)
        ses.commit()
    ses.close()
    return {"ok": True}


@app.post("/api/chat")
async def chat(req: Request):
    datos = await req.json()
    cid = datos.get("conversacion_id")
    mensaje = (datos.get("mensaje") or "").strip()

    cfg = storage.cargar_config()
    provs = proveedores(cfg)
    nube = cfg.get("modelos_nube", [])
    if not mensaje or not cid or not nube:
        return {"error": "Falta mensaje, chat o modelos de nube"}

    item = nube[0]
    prov = item["proveedor"]
    base_url = provs[prov]["base_url"]
    api_key = cfg["api_keys"].get(prov)
    modelo = item["modelo"]

    ses = SessionLocal()
    conv = ses.get(Conversacion, cid)
    if conv is None:
        ses.close()
        return {"error": "Chat no existe"}
    conv.mensajes.append(Mensaje(rol="user", contenido=mensaje))
    if conv.titulo == "Nuevo chat":
        conv.titulo = mensaje[:40]
    ses.commit()
    historial = [{"role": m.rol, "content": m.contenido} for m in conv.mensajes]

    async def generar():
        completo = ""
        try:
            async for trozo in iterate_in_threadpool(
                    chat_stream(base_url, modelo, historial, api_key)):
                completo += trozo
                yield trozo
        finally:
            conv.mensajes.append(Mensaje(rol="assistant", contenido=completo))
            ses.commit()
            ses.close()

    return StreamingResponse(generar(), media_type="text/plain")


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
