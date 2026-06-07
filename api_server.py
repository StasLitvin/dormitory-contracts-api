
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from contextlib import asynccontextmanager
import uvicorn
import os

from models import Contract, get_db, init_db

@asynccontextmanager
async def lifespan(app: FastAPI):

    init_db()
    print("База данных инициализирована")
    print("API сервер запущен на порту 5000")
    print("Документация доступна по адресу:")
    print(f"   - Local: http://localhost:5000/docs")
    print(f"   - Network: http://{get_local_ip()}:5000/docs")
    print("=" * 60)
    yield

    print("\nAPI сервер остановлен")

def get_local_ip():
    """Получение локального IP адреса"""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "YOUR_IP"

app = FastAPI(
    title="API Договоров с PostgreSQL",
    version="2.0.1",
    description="REST API для управления договорами образовательного учреждения",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ContractSearchRequest(BaseModel):
    fio: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    end_date_from: Optional[str] = None
    end_date_to: Optional[str] = None
    contract_type: Optional[str] = None
    course: Optional[str] = None
    specialty: Optional[str] = None
    education_form: Optional[str] = None
    status: Optional[str] = None
    program: Optional[str] = None
    academic_year: Optional[str] = None
    limit: Optional[int] = None

    class Config:
        json_schema_extra = {
            "example": {
                "fio": "Иванов",
                "status": "Подписан",
                "education_form": "Очная",
                "limit": 10
            }
        }

def parse_date_param(date_str: str) -> Optional[datetime]:
    """Парсинг даты из параметра запроса"""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except:
        return None

@app.get("/")
def root():
    """
    Корневой эндпоинт с информацией о сервисе
    """
    return {
        "status": "running",
        "service": "Contracts API Server",
        "version": "2.0.1",
        "database": "PostgreSQL",
        "server_time": datetime.now().isoformat(),
        "endpoints": {
            "GET /": "Информация о сервисе",
            "GET /health": "Проверка здоровья сервиса",
            "POST /search": "Поиск договоров по критериям",
            "GET /stats": "Статистика по договорам",
            "GET /contract/{number}": "Получить договор по номеру",
            "GET /expiring": "Истекающие договоры",
            "GET /docs": "Интерактивная документация Swagger",
            "GET /redoc": "Документация ReDoc"
        }
    }

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """
    Проверка работоспособности API и БД
    """
    try:
        count = db.query(func.count(Contract.id)).scalar()
        return {
            "status": "healthy",
            "database": "connected",
            "total_contracts": count,
            "timestamp": datetime.now().isoformat(),
            "server_ip": get_local_ip()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.post("/search", tags=["Contracts"])
def search_contracts(
        params: ContractSearchRequest,
        db: Session = Depends(get_db)
):
    """
    Поиск договоров по различным критериям

    **Примеры использования:**

    1. Поиск по ФИО:
    ```json
    {"fio": "Иванов"}
    ```

    2. Поиск активных договоров:
    ```json
    {"status": "Подписан"}
    ```

    3. Поиск по специальности и курсу:
    ```json
    {"specialty": "Экономика", "course": "Первый"}
    ```

    4. Поиск договоров, подписанных после даты:
    ```json
    {"date_from": "2023-01-01"}
    ```
    """
    query = db.query(Contract)

    if params.fio:
        query = query.filter(
            or_(
                Contract.registrator_zakazchik.ilike(f"%{params.fio}%"),
                Contract.prozhivayushchij.ilike(f"%{params.fio}%")
            )
        )

    if params.date_from:
        date_from = parse_date_param(params.date_from)
        if date_from:
            query = query.filter(Contract.dogovor_data_dogovora >= date_from)

    if params.date_to:
        date_to = parse_date_param(params.date_to)
        if date_to:
            query = query.filter(Contract.dogovor_data_dogovora <= date_to)

    if params.end_date_from:
        end_from = parse_date_param(params.end_date_from)
        if end_from:
            query = query.filter(
                or_(
                    Contract.data_okonchaniya_obucheniya >= end_from,
                    Contract.okonchanie_prozhivaniya_data >= end_from
                )
            )

    if params.end_date_to:
        end_to = parse_date_param(params.end_date_to)
        if end_to:
            query = query.filter(
                or_(
                    Contract.data_okonchaniya_obucheniya <= end_to,
                    Contract.okonchanie_prozhivaniya_data <= end_to
                )
            )

    if params.contract_type:
        query = query.filter(Contract.dogovor_tip_objecta.ilike(f"%{params.contract_type}%"))

    if params.course:
        query = query.filter(Contract.kurs == params.course)

    if params.specialty:
        query = query.filter(Contract.specialnost.ilike(f"%{params.specialty}%"))

    if params.education_form:
        query = query.filter(
            or_(
                Contract.forma_obucheniya.ilike(f"%{params.education_form}%"),
                Contract.forma_obucheniya1.ilike(f"%{params.education_form}%")
            )
        )

    if params.status:
        query = query.filter(Contract.sostoyanie_dogovora.ilike(f"%{params.status}%"))

    if params.program:
        query = query.filter(Contract.programma_podgotovki.ilike(f"%{params.program}%"))

    if params.academic_year:
        query = query.filter(
            or_(
                Contract.uchebnyj_god == params.academic_year,
                Contract.uchebnyj_god1 == params.academic_year
            )
        )

    if params.limit is not None:
        query = query.limit(params.limit)

    results = query.all()

    contracts_list = []
    for contract in results:
        contracts_list.append({
            "id": contract.id,
            "ДоговорНомерДоговора": contract.dogovor_nomer_dogovora,
            "ДоговорДатаДоговора": contract.dogovor_data_dogovora.strftime(
                "%d.%m.%Y") if contract.dogovor_data_dogovora else None,
            "ДоговорТипОбъекта": contract.dogovor_tip_objecta,
            "РегистраторЗаказчик": contract.registrator_zakazchik,
            "Специальность": contract.specialnost,
            "Курс": contract.kurs,
            "ФормаОбучения": contract.forma_obucheniya or contract.forma_obucheniya1,
            "СостояниеДоговора": contract.sostoyanie_dogovora,
            "ПрограммаПодготовки": contract.programma_podgotovki,
            "УчебныйГод": contract.uchebnyj_god or contract.uchebnyj_god1,
            "НачалоОбученияДата": contract.nachalo_obucheniya_data.strftime(
                "%d.%m.%Y") if contract.nachalo_obucheniya_data else None,
            "ДатаОкончанияОбучения": contract.data_okonchaniya_obucheniya.strftime(
                "%d.%m.%Y") if contract.data_okonchaniya_obucheniya else None,
            "Проживающий": contract.prozhivayushchij,
            "Общежитие": contract.obshchezhitie,
            "Комната": contract.komnata
        })

    return {
        "success": True,
        "count": len(contracts_list),
        "contracts": contracts_list,
        "query_params": params.dict(exclude_none=True)
    }

@app.get("/stats", tags=["Statistics"])
def get_statistics(
        date_from: Optional[str] = Query(None, description="Начальная дата (YYYY-MM-DD)"),
        date_to: Optional[str] = Query(None, description="Конечная дата (YYYY-MM-DD)"),
        db: Session = Depends(get_db)
):
    """
    Получение статистики по договорам с группировкой

    **Пример:**
    ```
    GET /stats?date_from=2024-01-01&date_to=2024-12-31
    ```
    """
    query = db.query(Contract)

    if date_from:
        df = parse_date_param(date_from)
        if df:
            query = query.filter(Contract.dogovor_data_dogovora >= df)

    if date_to:
        dt = parse_date_param(date_to)
        if dt:
            query = query.filter(Contract.dogovor_data_dogovora <= dt)

    contracts = query.all()

    by_specialty = {}
    by_status = {}
    by_form = {}
    by_type = {}

    for c in contracts:

        spec = c.specialnost or "Не указано"
        by_specialty[spec] = by_specialty.get(spec, 0) + 1

        status = c.sostoyanie_dogovora or "Не указано"
        by_status[status] = by_status.get(status, 0) + 1

        form = c.forma_obucheniya or c.forma_obucheniya1 or "Не указано"
        by_form[form] = by_form.get(form, 0) + 1

        typ = c.dogovor_tip_objecta or "Не указано"
        by_type[typ] = by_type.get(typ, 0) + 1

    return {
        "total": len(contracts),
        "by_specialty": dict(sorted(by_specialty.items(), key=lambda x: x[1], reverse=True)[:10]),
        "by_status": by_status,
        "by_education_form": by_form,
        "by_contract_type": by_type
    }

@app.get("/contract/{contract_number}", tags=["Contracts"])
def get_contract(contract_number: str, db: Session = Depends(get_db)):
    """
    Получение подробной информации о договоре по номеру

    **Пример:**
    ```
    GET /contract/3436-1M10/1-25/26
    ```
    """
    contract = db.query(Contract).filter(
        Contract.dogovor_nomer_dogovora == contract_number
    ).first()

    if not contract:
        raise HTTPException(status_code=404, detail=f"Договор {contract_number} не найден")

    return {
        "success": True,
        "contract": {
            "id": contract.id,
            "ДоговорНомерДоговора": contract.dogovor_nomer_dogovora,
            "ДоговорДатаДоговора": contract.dogovor_data_dogovora.strftime(
                "%d.%m.%Y %H:%M:%S") if contract.dogovor_data_dogovora else None,
            "ДоговорТипОбъекта": contract.dogovor_tip_objecta,
            "РегистраторЗаказчик": contract.registrator_zakazchik,
            "Специальность": contract.specialnost,
            "Курс": contract.kurs,
            "ФормаОбучения": contract.forma_obucheniya or contract.forma_obucheniya1,
            "СостояниеДоговора": contract.sostoyanie_dogovora,
            "ПрограммаПодготовки": contract.programma_podgotovki,
            "УчебныйГод": contract.uchebnyj_god or contract.uchebnyj_god1,
            "НачалоОбученияДата": contract.nachalo_obucheniya_data.strftime(
                "%d.%m.%Y") if contract.nachalo_obucheniya_data else None,
            "ДатаОкончанияОбучения": contract.data_okonchaniya_obucheniya.strftime(
                "%d.%m.%Y") if contract.data_okonchaniya_obucheniya else None,
            "Проживающий": contract.prozhivayushchij,
            "Общежитие": contract.obshchezhitie,
            "Комната": contract.komnata,
            "РедакцияВариантЗаключенияДоговора": contract.redakciya_variant_zakljucheniya
        }
    }

@app.get("/expiring", tags=["Contracts"])
def get_expiring_contracts(
        days: int = Query(30, ge=1, le=365, description="Количество дней для проверки"),
        db: Session = Depends(get_db)
):
    """
    Получение договоров, срок действия которых истекает в ближайшее время

    **Пример:**
    ```
    GET /expiring?days=60
    ```
    """
    now = datetime.now()
    target_date = now + timedelta(days=days)

    contracts = db.query(Contract).filter(
        or_(
            and_(
                Contract.data_okonchaniya_obucheniya.isnot(None),
                Contract.data_okonchaniya_obucheniya >= now,
                Contract.data_okonchaniya_obucheniya <= target_date
            ),
            and_(
                Contract.okonchanie_prozhivaniya_data.isnot(None),
                Contract.okonchanie_prozhivaniya_data >= now,
                Contract.okonchanie_prozhivaniya_data <= target_date
            )
        )
    ).all()

    result = []
    for c in contracts:
        result.append({
            "ДоговорНомерДоговора": c.dogovor_nomer_dogovora,
            "РегистраторЗаказчик": c.registrator_zakazchik,
            "Специальность": c.specialnost,
            "ДатаОкончанияОбучения": c.data_okonchaniya_obucheniya.strftime(
                "%d.%m.%Y") if c.data_okonchaniya_obucheniya else None,
            "ОкончаниеПроживанияДата": c.okonchanie_prozhivaniya_data.strftime(
                "%d.%m.%Y") if c.okonchanie_prozhivaniya_data else None,
            "СостояниеДоговора": c.sostoyanie_dogovora,
            "ДнейДоИстечения": (c.data_okonchaniya_obucheniya - now).days if c.data_okonchaniya_obucheniya else (
                        c.okonchanie_prozhivaniya_data - now).days if c.okonchanie_prozhivaniya_data else None
        })

    return {
        "success": True,
        "count": len(result),
        "period_days": days,
        "check_date": now.strftime("%d.%m.%Y"),
        "target_date": target_date.strftime("%d.%m.%Y"),
        "contracts": result
    }

if __name__ == "__main__":
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=5000,
        reload=False,
        log_level="info",
        access_log=True
    )
