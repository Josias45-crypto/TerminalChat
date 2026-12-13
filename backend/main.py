"""Backend web de Black-Chat (FastAPI)."""
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import iterate_in_threadpool

from backend.core import storage
from backend.core.db import Conversacion, Mensaje, SessionLocal, crear_tablas
from backend.core.providers import chat_stream, modelos_disponibles, proveedores

app = FastAPI(title="Black-Chat")
crear_tablas()


@app.get("/api/health")
def health():
    return {"ok": True, "app": "Black-Chat"}


@app.get("/api/modelos")
def listar_modelos():
    cfg = storage.cargar_config()
    ms = modelos_disponibles(cfg)
    return [{"proveedor": m["proveedor"], "modelo": m["modelo"],
             "local": m["local"], "etiqueta": m["etiqueta"]} for m in ms]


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
    sel_prov = datos.get("proveedor")
    sel_mod = datos.get("modelo")

    cfg = storage.cargar_config()
    provs = proveedores(cfg)

    if sel_prov and sel_mod and sel_prov in provs:
        prov, modelo = sel_prov, sel_mod
    else:
        nube = cfg.get("modelos_nube", [])
        if not nube:
            return {"error": "No hay modelos configurados"}
        prov, modelo = nube[0]["proveedor"], nube[0]["modelo"]

    base_url = provs[prov]["base_url"]
    api_key = cfg["api_keys"].get(prov)

    if not mensaje or not cid:
        return {"error": "Falta mensaje o chat"}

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
