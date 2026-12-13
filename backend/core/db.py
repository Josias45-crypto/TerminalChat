"""Base de datos (SQLAlchemy). Local: SQLite; escalable: Postgres via DATABASE_URL."""
import datetime as dt
import os

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine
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


def crear_tablas():
    Base.metadata.create_all(engine)
