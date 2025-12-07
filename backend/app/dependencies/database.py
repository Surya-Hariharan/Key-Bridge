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
