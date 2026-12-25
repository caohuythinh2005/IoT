from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

if settings.uses_postgres:
    # A hosted database drops idle connections and allows few of them. Times are stored as naive UTC.
    engine = create_engine(
        settings.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1),
        pool_pre_ping=True, pool_size=3, max_overflow=2,
        connect_args={"options": "-c timezone=UTC", "connect_timeout": 10})
else:
    # check_same_thread=False allows FastAPI multi-threading
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Dependency for obtaining a SQLAlchemy DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
