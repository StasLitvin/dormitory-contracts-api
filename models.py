
from sqlalchemy import Column, String, DateTime, Integer, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from typing import Optional

Base = declarative_base()

class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    dogovor_data_dogovora = Column(DateTime, nullable=True)
    dogovor_tip_objecta = Column(String(255), nullable=True)
    dogovor_nomer_dogovora = Column(String(100), unique=True, nullable=False)
    dogovor_data_okonchaniya = Column(DateTime, nullable=True)

    registrator_zakazchik = Column(String(255), nullable=True)

    uchebnyj_god = Column(String(50), nullable=True)
    kurs = Column(String(50), nullable=True)
    specialnost = Column(String(255), nullable=True)
    programma_podgotovki = Column(String(255), nullable=True)
    forma_obucheniya = Column(String(100), nullable=True)
    rabochij_plan = Column(Text, nullable=True)

    prozhivayushchij = Column(String(255), nullable=True)
    komnata = Column(String(255), nullable=True)
    nachalo_prozhivaniya_data = Column(DateTime, nullable=True)
    okonchanie_prozhivaniya_data = Column(DateTime, nullable=True)
    forma_obucheniya1 = Column(String(100), nullable=True)
    uchebnyj_god1 = Column(String(50), nullable=True)
    obshchezhitie = Column(String(255), nullable=True)

    sostoyanie_dogovora = Column(String(100), nullable=True)
    redakciya_variant_zakljucheniya = Column(String(100), nullable=True)

    nachalo_obucheniya_data = Column(DateTime, nullable=True)
    data_okonchaniya_obucheniya = Column(DateTime, nullable=True)
    okonchanie_obucheniya_data_fakt = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Contract {self.dogovor_nomer_dogovora}: {self.registrator_zakazchik}>"

DATABASE_URL = "postgresql+psycopg2://postgres:PASSWORD@localhost:5432/Dog_API?client_encoding=utf8"

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Создание всех таблиц в БД"""
    Base.metadata.create_all(bind=engine)
    print("База данных инициализирована")

def get_db():
    """Получение сессии БД"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
