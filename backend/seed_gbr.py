import sys
import os

# Добавляем текущую папку в пути поиска модулей
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, Base
from models import GBRUnit

# Гарантируем создание таблицы, если её нет
Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    # Проверка, чтобы не дублировать данные при повторном запуске
    if db.query(GBRUnit).count() > 0:
        print("⏭️ Таблица gbr_units уже заполнена. Пропускаем.")
    else:
        # Список тестовых экипажей
        units = [
            GBRUnit(callsign="ГБР-01", route_type="Город", status="active"),
            GBRUnit(callsign="ГБР-02", route_type="Город", status="on_route"),
            GBRUnit(callsign="ГБР-03", route_type="Город", status="off_duty"),
            GBRUnit(callsign="ГБР-04", route_type="Город", status="replacing", replaces_callsign="ГБР-02"),
            GBRUnit(callsign="ГБР-05", route_type="Город", status="maintenance"),
            GBRUnit(callsign="ГБР-06", route_type="Город", status="active"),
            GBRUnit(callsign="ГБР-07", route_type="Область", status="on_route"),
            GBRUnit(callsign="ГБР-08", route_type="Область", status="active"),
            GBRUnit(callsign="ГБР-09", route_type="Область", status="off_duty"),
            GBRUnit(callsign="ГБР-10", route_type="Область", status="maintenance"),
        ]
        
        db.add_all(units)
        db.commit()
        print(f"✅ Успешно добавлено {len(units)} экипажей ГБР (6 Город, 4 Область)")

except Exception as e:
    db.rollback()
    print(f"❌ Ошибка при заполнении: {e}")
finally:
    db.close()