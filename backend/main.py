"""Backend web de Black-Chat (FastAPI)."""
import os
import tempfile

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import iterate_in_threadpool, run_in_threadpool

from backend.core import storage, voz
from backend.core.db import (Conversacion, Mensaje, Personalidad, SessionLocal,
                             crear_tablas)
from backend.core.providers import (PROVEEDORES_BASE, chat_stream,
                                    modelos_disponibles, proveedores)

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


# ---------- Gestión de modelos de nube (config.json) ----------

def _err_modelo(e):
    return JSONResponse({"error": str(e)}, status_code=e.codigo)


@app.get("/api/modelos_nube")
def listar_modelos_nube():
    cfg = storage.cargar_config()
    provs = proveedores(cfg)
    return {
        "modelos": cfg["modelos_nube"],
        "proveedores": [{"nombre": n, "local": d["local"],
                         "tiene_key": bool(cfg["api_keys"].get(n))}
                        for n, d in provs.items()],
    }


@app.post("/api/modelos_nube")
async def crear_modelo_nube(req: Request):
    d = await req.json()
    try:
        provs = proveedores(storage.cargar_config())
        return storage.crear_modelo_nube(provs, d.get("proveedor"), d.get("modelo"), d.get("etiqueta"))
    except storage.ErrorModelo as e:
        return _err_modelo(e)


@app.put("/api/modelos_nube/{indice}")
async def editar_modelo_nube(indice: int, req: Request):
    d = await req.json()
    try:
        provs = proveedores(storage.cargar_config())
        return storage.editar_modelo_nube(indice, provs, d.get("proveedor"), d.get("modelo"), d.get("etiqueta"))
    except storage.ErrorModelo as e:
        return _err_modelo(e)


@app.delete("/api/modelos_nube/{indice}")
def borrar_modelo_nube(indice: int):
    try:
        storage.borrar_modelo_nube_indice(indice)
        return {"ok": True}
    except storage.ErrorModelo as e:
        return _err_modelo(e)


# Misma gestión, identificando cada modelo por proveedor+modelo (no por índice).

async def _json(req):
    try:
        d = await req.json()
    except Exception:
        return {}
    return d if isinstance(d, dict) else {}


@app.get("/api/modelos-nube")
def listar_modelos_nube_v2():
    return storage.cargar_config()["modelos_nube"]


@app.post("/api/modelos-nube")
async def crear_modelo_nube_v2(req: Request):
    d = await _json(req)
    try:
        provs = proveedores(storage.cargar_config())
        m = storage.crear_modelo_nube(provs, d.get("proveedor"), d.get("modelo"), d.get("etiqueta"))
        return JSONResponse(m, status_code=201)
    except storage.ErrorModelo as e:
        return _err_modelo(e)


@app.put("/api/modelos-nube")
async def editar_modelo_nube_v2(req: Request):
    """{proveedor, modelo} identifica; etiqueta, nuevo_proveedor, nuevo_modelo cambian."""
    d = await _json(req)
    try:
        provs = proveedores(storage.cargar_config())
        return storage.editar_modelo_por_clave(
            provs, d.get("proveedor"), d.get("modelo"),
            nuevo_proveedor=d.get("nuevo_proveedor"), nuevo_modelo=d.get("nuevo_modelo"),
            etiqueta=d.get("etiqueta"))
    except storage.ErrorModelo as e:
        return _err_modelo(e)


@app.delete("/api/modelos-nube")
async def borrar_modelo_nube_v2(req: Request, proveedor: str = "", modelo: str = ""):
    """Acepta ?proveedor=..&modelo=.. o un JSON {proveedor, modelo}."""
    d = await _json(req)
    try:
        storage.borrar_modelo_por_clave(proveedor or d.get("proveedor"), modelo or d.get("modelo"))
        return {"ok": True}
    except storage.ErrorModelo as e:
        return _err_modelo(e)


@app.get("/api/proveedores")
def listar_proveedores():
    cfg = storage.cargar_config()
    return [{"nombre": n, "base_url": p["base_url"], "local": p["local"],
             "de_fabrica": n in PROVEEDORES_BASE,
             "tiene_key": bool(cfg["api_keys"].get(n)),
             "api_key": storage.enmascarar(cfg["api_keys"].get(n))}
            for n, p in proveedores(cfg).items()]


@app.post("/api/proveedores")
async def guardar_proveedor(req: Request):
    """{nombre, api_key?, base_url?, borrar_key?}. Devuelve la key ENMASCARADA."""
    d = await _json(req)
    try:
        storage.actualizar_proveedor(
            proveedores(storage.cargar_config()), d.get("nombre"),
            api_key=d.get("api_key"), base_url=d.get("base_url"),
            borrar_key=bool(d.get("borrar_key")))
    except storage.ErrorModelo as e:
        return _err_modelo(e)
    nombre = d["nombre"].strip()
    return next(p for p in listar_proveedores() if p["nombre"] == nombre)


@app.get("/api/voces")
def listar_voces():
    return voz.voces_disponibles()


@app.post("/api/tts")
async def tts(req: Request):
    d = await req.json()
    clave = d.get("voz", "hombre")
    if voz.es_nube(clave):
        key = (storage.cargar_config().get("api_keys") or {}).get("openrouter")
        if key:
            try:
                audio = await run_in_threadpool(
                    voz.sintetizar_openrouter, d.get("texto", ""),
                    clave[len(voz.PREFIJO_NUBE):], d.get("instrucciones", ""), key)
                return Response(content=audio, media_type="audio/mpeg")
            except Exception as e:
                aviso = str(e)[:150]
        else:
            aviso = "falta api_keys.openrouter"
        # Si la nube falla, cae a Piper para no quedarse mudo
        audio = await run_in_threadpool(voz.sintetizar, d.get("texto", ""), "hombre")
        return Response(content=audio, media_type="audio/wav",
                        headers={"X-Voz-Aviso": "".join(c for c in aviso if 32 <= ord(c) < 127)})
    audio = await run_in_threadpool(voz.sintetizar, d.get("texto", ""), clave)
    return Response(content=audio, media_type="audio/wav")


@app.post("/api/stt")
async def stt(archivo: UploadFile = File(...)):
    datos = await archivo.read()
    if not datos:
        return JSONResponse({"texto": "", "error": "Audio vacío"}, status_code=400)
    try:
        await run_in_threadpool(voz.preparar_stt)
    except RuntimeError as e:
        return JSONResponse({"texto": "", "error": str(e)}, status_code=503)
    # archivo temporal único (grabaciones y notas adjuntas pueden llegar a la vez)
    sufijo = os.path.splitext(archivo.filename or "")[1][:8] or ".webm"
    fd, ruta = tempfile.mkstemp(prefix="bc_stt_", suffix=sufijo)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(datos)
        texto = await run_in_threadpool(voz.transcribir, ruta)
    except Exception:
        return JSONResponse({"texto": "", "error": "No se pudo leer el audio (formato no soportado o archivo dañado)"},
                            status_code=400)
    finally:
        os.unlink(ruta)
    return {"texto": texto}


@app.get("/api/personalidades")
def listar_personalidades():
    ses = SessionLocal()
    ps = ses.query(Personalidad).order_by(Personalidad.nombre).all()
    r = [{"id": p.id, "nombre": p.nombre, "sistema": p.sistema} for p in ps]
    ses.close()
    return r


@app.post("/api/personalidades")
async def guardar_personalidad(req: Request):
    d = await req.json()
    ses = SessionLocal()
    p = ses.get(Personalidad, d["id"]) if d.get("id") else None
    if p is None:
        p = Personalidad()
        ses.add(p)
    p.nombre = (d.get("nombre") or "Sin nombre").strip() or "Sin nombre"
    p.sistema = d.get("sistema") or ""
    ses.commit()
    r = {"id": p.id, "nombre": p.nombre, "sistema": p.sistema}
    ses.close()
    return r


@app.delete("/api/personalidades/{pid}")
def borrar_personalidad(pid: int):
    ses = SessionLocal()
    p = ses.get(Personalidad, pid)
    if p:
        ses.delete(p)
        ses.commit()
    ses.close()
    return {"ok": True}


def _config_chat(c):
    return {"proveedor": c.proveedor, "modelo": c.modelo,
            "personalidad_id": c.personalidad_id}


def _aplicar_config_chat(c, d):
    """Copia a la conversación solo los campos presentes en d."""
    if "proveedor" in d:
        c.proveedor = (d.get("proveedor") or "").strip() or None
    if "modelo" in d:
        c.modelo = (d.get("modelo") or "").strip() or None
    if "personalidad_id" in d:
        try:
            c.personalidad_id = int(d["personalidad_id"]) if d["personalidad_id"] not in (None, "") else None
        except (TypeError, ValueError):
            c.personalidad_id = None


@app.get("/api/chats")
def listar_chats():
    ses = SessionLocal()
    convs = ses.query(Conversacion).order_by(Conversacion.id.desc()).all()
    datos = [{"id": c.id, "titulo": c.titulo, **_config_chat(c)} for c in convs]
    ses.close()
    return datos


@app.post("/api/chats")
async def crear_chat(req: Request):
    # opcional: {proveedor, modelo, personalidad_id} seleccionados al crearlo
    try:
        d = await req.json()
    except Exception:
        d = {}
    ses = SessionLocal()
    c = Conversacion()
    _aplicar_config_chat(c, d if isinstance(d, dict) else {})
    ses.add(c)
    ses.commit()
    r = {"id": c.id, "titulo": c.titulo, **_config_chat(c)}
    ses.close()
    return r


@app.patch("/api/chats/{cid}")
async def actualizar_chat(cid: int, req: Request):
    """Cambia modelo/personalidad de un chat sin enviar mensaje."""
    d = await req.json()
    ses = SessionLocal()
    c = ses.get(Conversacion, cid)
    if c is None:
        ses.close()
        return JSONResponse({"error": "No existe"}, status_code=404)
    _aplicar_config_chat(c, d if isinstance(d, dict) else {})
    ses.commit()
    r = {"id": c.id, "titulo": c.titulo, **_config_chat(c)}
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
    r = {"id": c.id, "titulo": c.titulo, **_config_chat(c), "mensajes": msgs}
    ses.close()
    return r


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
    imagenes = datos.get("imagenes") or []
    sistema = (datos.get("sistema") or "").strip()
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

    if (not mensaje and not imagenes) or not cid:
        return {"error": "Falta mensaje o chat"}

    texto_guardar = mensaje or "(imagen)"

    ses = SessionLocal()
    conv = ses.get(Conversacion, cid)
    if conv is None:
        ses.close()
        return {"error": "Chat no existe"}
    conv.proveedor, conv.modelo = prov, modelo
    if "personalidad_id" in datos:
        _aplicar_config_chat(conv, {"personalidad_id": datos.get("personalidad_id")})
    conv.mensajes.append(Mensaje(rol="user", contenido=texto_guardar))
    if conv.titulo == "Nuevo chat":
        conv.titulo = texto_guardar[:40]
    ses.commit()

    historial = []
    if sistema:
        historial.append({"role": "system", "content": sistema})
    historial += [{"role": m.rol, "content": m.contenido} for m in conv.mensajes]

    if imagenes:
        partes = [{"type": "text", "text": mensaje or "¿Qué hay en esta imagen?"}]
        for u in imagenes:
            partes.append({"type": "image_url", "image_url": {"url": u}})
        historial[-1]["content"] = partes

    async def generar():
        completo = ""
        try:
            async for trozo in iterate_in_threadpool(
                    chat_stream(base_url, modelo, historial, api_key)):
                completo += trozo
                yield trozo
        except Exception as e:
            msg = str(e)
            if "image" in msg.lower():
                completo = "⚠️ Este modelo no puede ver imágenes. Elige uno con visión (p. ej. Qwen2.5-VL)."
            else:
                completo = "⚠️ Error del modelo: " + msg[:200]
            yield completo
        finally:
            conv.mensajes.append(Mensaje(rol="assistant", contenido=completo))
            ses.commit()
            ses.close()

    return StreamingResponse(generar(), media_type="text/plain")


_voz_pendiente = []


@app.post("/api/voz-entrada")
async def voz_entrada_post(req: Request):
    d = await req.json()
    t = (d.get("texto") or "").strip()
    if t:
        _voz_pendiente.append(t)
    return {"ok": True}


@app.get("/api/voz-entrada")
def voz_entrada_get():
    return {"texto": _voz_pendiente.pop(0) if _voz_pendiente else ""}


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
