from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from ..config.settings import settings
from ..storage.models import Base


engine = create_engine(settings.DB_URL)
SessionLocal = scoped_session(sessionmaker(bind=engine, autocommit=False, autoflush=False))


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from ..config.settings import settings

_engine = create_engine(settings.DB_URL, pool_pre_ping=True, future=True)
_SessionLocal = scoped_session(sessionmaker(bind=_engine, autoflush=False, autocommit=False))

def get_db():
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()
