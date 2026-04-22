try:
    # Package mode: `python -m backend.add_test_questions`
    from .database import SessionLocal, engine, Base
    from .models import Question, AnswerOption
except ImportError:
    # Script mode: `python add_test_questions.py` from backend directory
    from database import SessionLocal, engine, Base
    from models import Question, AnswerOption

Base.metadata.create_all(bind=engine)

questions_data = [
    {"regulation_code": "ПЦО-01", "type": "single", "text": "Какое максимальное время реакции диспетчера на аварийный сигнал?", "difficulty": 2, "base_points": 10.0, "is_critical": True, "explanation": "Согласно регламенту ПЦО-01, время реакции не должно превышать 15 секунд.", "options": [("5 секунд", False), ("15 секунд", True), ("30 секунд", False), ("1 минута", False)]},
    {"regulation_code": "ПЦО-02", "type": "single", "text": "Что необходимо сделать в первую очередь при получении сигнала о пожаре?", "difficulty": 3, "base_points": 15.0, "is_critical": True, "explanation": "Первоочередная задача — оповестить пожарную охрану и эвакуировать персонал.", "options": [("Записать в журнал", False), ("Оповестить пожарную охрану", True), ("Сообщить руководителю", False), ("Проверить камеру", False)]},
    {"regulation_code": "ПЦО-03", "type": "single", "text": "Какой цвет индикатора означает нормальную работу системы?", "difficulty": 1, "base_points": 5.0, "is_critical": False, "explanation": "Зелёный цвет означает штатный режим работы.", "options": [("Красный", False), ("Жёлтый", False), ("Зелёный", True), ("Синий", False)]},
    {"regulation_code": "ПЦО-04", "type": "single", "text": "Как часто необходимо проводить проверку резервных каналов связи?", "difficulty": 4, "base_points": 20.0, "is_critical": False, "explanation": "Проверка резервных каналов проводится еженедельно согласно регламенту.", "options": [("Ежедневно", False), ("Еженедельно", True), ("Ежемесячно", False), ("Ежеквартально", False)]},
    {"regulation_code": "ПЦО-05", "type": "single", "text": "Кто имеет право отключать систему пожаротушения?", "difficulty": 5, "base_points": 25.0, "is_critical": True, "explanation": "Отключение возможно только по письменному распоряжению главного инженера.", "options": [("Любой диспетчер", False), ("Начальник смены", False), ("По распоряжению главного инженера", True), ("Технический специалист", False)]},
]

db = SessionLocal()
try:
    added = 0
    for q_data in questions_data:
        # ✅ FIX [Low]: Идемпотентность — не дублируем существующие вопросы
        if db.query(Question).filter_by(text=q_data["text"]).first():
            continue
            
        q = Question(**{k: v for k, v in q_data.items() if k != "options"})
        db.add(q)
        db.flush()
        for idx, (txt, correct) in enumerate(q_data["options"]):
            db.add(AnswerOption(question_id=q.id, option_text=txt, is_correct=correct, sort_order=idx))
        added += 1
    db.commit()
    print(f"✅ Добавлено новых вопросов: {added}")
except Exception as e:
    db.rollback()
    print(f"❌ Ошибка: {e}")
finally:
    db.close()