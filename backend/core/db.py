"""Base de datos (SQLAlchemy). Local: SQLite; escalable: Postgres via DATABASE_URL."""
import datetime as dt
import json
import os

from sqlalchemy import (DateTime, ForeignKey, Integer, String, Text,
                        create_engine, inspect, text)
from sqlalchemy.orm import (DeclarativeBase, Mapped, mapped_column,
                            relationship, sessionmaker)

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_URL = os.environ.get("DATABASE_URL", f"sqlite:///{RAIZ}/blackchat.db")

_args = {"check_same_thread": False} if DB_URL.startswith("sqlite") else {}
engine = create_engine(DB_URL, echo=False, connect_args=_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Conversacion(Base):
    __tablename__ = "conversaciones"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200), default="Nuevo chat")
    creado: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    # modelo y personalidad con los que se usa este chat (se restauran al abrirlo)
    proveedor: Mapped[str | None] = mapped_column(String(100), nullable=True)
    modelo: Mapped[str | None] = mapped_column(String(300), nullable=True)
    personalidad_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mensajes: Mapped[list["Mensaje"]] = relationship(
        back_populates="conversacion", cascade="all, delete-orphan",
        order_by="Mensaje.id")


class Mensaje(Base):
    __tablename__ = "mensajes"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversacion_id: Mapped[int] = mapped_column(ForeignKey("conversaciones.id"))
    rol: Mapped[str] = mapped_column(String(20))
    contenido: Mapped[str] = mapped_column(Text)
    conversacion: Mapped["Conversacion"] = relationship(back_populates="mensajes")


class Personalidad(Base):
    __tablename__ = "personalidades"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    sistema: Mapped[str] = mapped_column(Text, default="")


# Columnas añadidas después de crear la base: (tabla, columna, tipo SQL)
_COLUMNAS_NUEVAS = [
    ("conversaciones", "proveedor", "VARCHAR(100)"),
    ("conversaciones", "modelo", "VARCHAR(300)"),
    ("conversaciones", "personalidad_id", "INTEGER"),
]


def _migrar():
    """Añade las columnas que falten sin tocar los datos (ALTER TABLE ADD COLUMN)."""
    insp = inspect(engine)
    with engine.begin() as con:
        for tabla, col, tipo in _COLUMNAS_NUEVAS:
            existentes = {c["name"] for c in insp.get_columns(tabla)}
            if col not in existentes:
                con.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col} {tipo}"))


ARCHIVO_SEMILLA = os.path.join(RAIZ, "backend", "personalidades_base.json")


def _sembrar_personalidades():
    """Crea las personalidades por defecto que falten (por nombre).
    Nunca duplica ni sobrescribe las que el usuario ya tenga o haya editado."""
    try:
        with open(ARCHIVO_SEMILLA, encoding="utf-8") as f:
            semilla = json.load(f)
    except (OSError, ValueError):
        return
    ses = SessionLocal()
    try:
        existentes = {n for (n,) in ses.query(Personalidad.nombre)}
        for p in semilla:
            if p.get("nombre") and p["nombre"] not in existentes:
                ses.add(Personalidad(nombre=p["nombre"], sistema=p.get("sistema", "")))
        ses.commit()
    finally:
        ses.close()


def crear_tablas():
    Base.metadata.create_all(engine)
    _migrar()
    _sembrar_personalidades()
