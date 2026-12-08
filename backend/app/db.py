import os
from sqlalchemy import create_engine, String, Integer, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

URL = os.getenv('DATABASE_URL', 'sqlite:///./incidentiq.db')
engine = create_engine(URL, connect_args={'check_same_thread': False} if URL.startswith('sqlite') else {}, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(254), unique=True)
    password: Mapped[str]=mapped_column(Text)
    role: Mapped[str]=mapped_column(String(20), default='engineer')
class Incident(Base):
    __tablename__='incidents'
    id: Mapped[int]=mapped_column(primary_key=True)
    owner: Mapped[int]=mapped_column(ForeignKey('users.id'), index=True)
    title: Mapped[str]=mapped_column(String(200))
    service: Mapped[str]=mapped_column(String(80))
    severity: Mapped[str]=mapped_column(String(10))
    status: Mapped[str]=mapped_column(String(20), default='open')
    created: Mapped[str]=mapped_column(String(40))
    resolved: Mapped[str|None]=mapped_column(String(40), nullable=True)
    telemetry: Mapped[dict]=mapped_column(JSON)
    investigation: Mapped[dict|None]=mapped_column(JSON, nullable=True)
class Document(Base):
    __tablename__='documents'
    __table_args__=(UniqueConstraint('owner','name','version'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    owner: Mapped[int]=mapped_column(ForeignKey('users.id'), index=True)
    name: Mapped[str]=mapped_column(String(200))
    version: Mapped[int]=mapped_column(Integer)
    service: Mapped[str]=mapped_column(String(80), default='all')
    visibility: Mapped[str]=mapped_column(String(20), default='private')
class Chunk(Base):
    __tablename__='chunks'
    id: Mapped[int]=mapped_column(primary_key=True)
    document_id: Mapped[int]=mapped_column(ForeignKey('documents.id'), index=True)
    position: Mapped[int]=mapped_column(Integer)
    text: Mapped[str]=mapped_column(Text)
    embedding: Mapped[list]=mapped_column(JSON)
class Action(Base):
    __tablename__='actions'
    id: Mapped[int]=mapped_column(primary_key=True)
    incident_id: Mapped[int]=mapped_column(ForeignKey('incidents.id'), index=True)
    owner: Mapped[int]=mapped_column(ForeignKey('users.id'))
    kind: Mapped[str]=mapped_column(String(40))
    status: Mapped[str]=mapped_column(String(20), default='pending')
    result: Mapped[str]=mapped_column(Text, default='')
class Audit(Base):
    __tablename__='audit'
    id: Mapped[int]=mapped_column(primary_key=True)
    actor: Mapped[int]=mapped_column(ForeignKey('users.id'), index=True)
    event: Mapped[str]=mapped_column(String(80))
    detail: Mapped[str]=mapped_column(Text)
    created: Mapped[str]=mapped_column(String(40))
class Evaluation(Base):
    __tablename__='evaluations'
    id: Mapped[int]=mapped_column(primary_key=True)
    owner: Mapped[int]=mapped_column(ForeignKey('users.id'), index=True)
    result: Mapped[dict]=mapped_column(JSON)

def db_session():
    with Session() as db: yield db
