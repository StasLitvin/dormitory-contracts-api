
import json
from datetime import datetime
from models import Contract, engine, SessionLocal, init_db
from sqlalchemy.orm import Session

def parse_date(date_str: str) -> datetime | None:
    """Парсинг даты из строки"""
    if not date_str or date_str == "null" or date_str == "None":
        return None

    try:

        return datetime.strptime(date_str.split()[0], "%d.%m.%Y")
    except:
        try:

            return datetime.fromisoformat(date_str)
        except:
            return None

def load_contracts_from_json(json_file: str = "договора_compact.json"):
    """Загрузка договоров из JSON в PostgreSQL"""

    init_db()

    print(f"Чтение файла {json_file}...")
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Найдено {len(data)} договоров")

    db: Session = SessionLocal()

    loaded_count = 0
    skipped_count = 0
    error_count = 0

    for idx, contract_data in enumerate(data, 1):
        try:

            existing = db.query(Contract).filter(
                Contract.dogovor_nomer_dogovora == contract_data.get("ДоговорНомерДоговора")
            ).first()

            if existing:
                skipped_count += 1
                continue

            contract = Contract(
                dogovor_data_dogovora=parse_date(contract_data.get("ДоговорДатаДоговора")),
                dogovor_tip_objecta=contract_data.get("ДоговорТипОбъекта"),
                dogovor_nomer_dogovora=contract_data.get("ДоговорНомерДоговора"),
                dogovor_data_okonchaniya=parse_date(contract_data.get("ДоговорДатаОкончания")),
                registrator_zakazchik=contract_data.get("РегистраторЗаказчик"),
                uchebnyj_god=contract_data.get("УчебныйГод"),
                kurs=contract_data.get("Курс"),
                specialnost=contract_data.get("Специальность"),
                programma_podgotovki=contract_data.get("ПрограммаПодготовки"),
                forma_obucheniya=contract_data.get("ФормаОбучения"),
                rabochij_plan=contract_data.get("РабочийПлан"),
                prozhivayushchij=contract_data.get("Проживающий"),
                komnata=contract_data.get("Комната"),
                nachalo_prozhivaniya_data=parse_date(contract_data.get("НачалоПроживанияДата")),
                okonchanie_prozhivaniya_data=parse_date(contract_data.get("ОкончаниеПроживанияДата")),
                forma_obucheniya1=contract_data.get("ФормаОбучения1"),
                uchebnyj_god1=contract_data.get("УчебныйГод1"),
                obshchezhitie=contract_data.get("Общежитие"),
                sostoyanie_dogovora=contract_data.get("СостояниеДоговора"),
                redakciya_variant_zakljucheniya=contract_data.get("РедакцияВариантЗаключенияДоговора"),
                nachalo_obucheniya_data=parse_date(contract_data.get("НачалоОбученияДата")),
                data_okonchaniya_obucheniya=parse_date(contract_data.get("ДатаОкончанияОбучения")),
                okonchanie_obucheniya_data_fakt=parse_date(contract_data.get("ОкончаниеОбученияДатаФАКТ"))
            )

            db.add(contract)
            loaded_count += 1

            if loaded_count % 100 == 0:
                db.commit()
                print(f"Загружено {loaded_count} договоров...")

        except Exception as e:
            error_count += 1
            print(f"Ошибка при загрузке договора #{idx}: {e}")
            db.rollback()
            continue

    db.commit()
    db.close()

    print("\n" + "=" * 50)
    print(f"Загрузка завершена!")
    print(f"Загружено: {loaded_count}")
    print(f" Пропущено (дубликаты): {skipped_count}")
    print(f"Ошибок: {error_count}")
    print("=" * 50)

if __name__ == "__main__":
    load_contracts_from_json()
