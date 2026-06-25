from sqlalchemy import Boolean, Column, DateTime, Integer, JSON, String, Text, create_engine, func
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Service(Base):
    __tablename__ = "services"

    id = Column(String(80), primary_key=True)
    name = Column(String(160), nullable=False)
    url = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(80), nullable=False)
    status = Column(String(80), nullable=False, default="active")
    required_roles = Column(JSON, nullable=False, default=list)
    protected = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event = Column(String(120), nullable=False)
    actor_sub = Column(String(160), nullable=True)
    actor_email = Column(String(255), nullable=True)
    resource = Column(String(255), nullable=True)
    decision = Column(String(80), nullable=False)
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db():
    Base.metadata.create_all(bind=engine)
