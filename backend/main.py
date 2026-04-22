from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, date, time
import os

# Импорт моделей
try:
    from .database import Base, engine, SessionLocal, init_db
    from . import models, schemas
except ImportError:
    from database import Base, engine, SessionLocal, init_db
    import models, schemas

app = FastAPI(title="Система управления ПЦО", version="1.1.0")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

# ==================== HELPER ====================
def log_activity(user_id: int, action: str, details: str, db: Session):
    log = models.ActivityLog(user_id=user_id, action=action, details=details)
    db.add(log)
    db.commit()

# ==================== STARTUP & SEEDING ====================
@app.on_event("startup")
def startup():
    init_db()
    Base.metadata.create_all(bind=engine)
    
    # Автоматическое добавление реальных диспетчеров
    dispatchers = [
        "Хоромская Т.А.", "Тер-Симонян Н.Е.", "Подорожная А.И.",
        "Сакович Т.А.", "Кравченко В.В.", "Чернявская О.Б.",
        "Озерянская Г.С.", "Низовцева А.Г.", "Юсупова В.А.",
        "Жабская Н.Е.", "Мартиросян К.В.", "Сурмий Е.О."
    ]
    with SessionLocal() as db:
        for name in dispatchers:
            if not db.query(models.User).filter_by(full_name=name).first():
                user = models.User(
                    login=name.replace(" ", "_").lower().replace(".", ""),
                    full_name=name,
                    role="dispatcher",
                    department="ПЦО"
                )
                db.add(user)
                db.flush()
                db.add(models.RatingCache(user_id=user.id, cumulative_score=0.0))
        db.commit()

# ==================== PAGES ====================
@app.get("/")
async def root():
    return FileResponse(os.path.join(BASE_DIR, "app.html"))

# ==================== USERS ====================
@app.post("/auth/identify")
def identify_user(full_name: str, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(full_name=full_name.strip()).first()
    if not user:
        user = models.User(full_name=full_name.strip(), login=full_name.strip().replace(" ", "_").lower())
        db.add(user)
        db.flush()
        db.add(models.RatingCache(user_id=user.id, cumulative_score=0.0))
        db.commit()
    return {"user_id": user.id, "full_name": user.full_name}

@app.post("/users/add")
def add_dispatcher(full_name: str, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(full_name=full_name.strip()).first():
        raise HTTPException(400, "Диспетчер уже существует")
    user = models.User(full_name=full_name.strip(), login=full_name.strip().replace(" ", "_").lower())
    db.add(user)
    db.flush()
    db.add(models.RatingCache(user_id=user.id, cumulative_score=0.0))
    db.commit()
    return {"user_id": user.id, "full_name": user.full_name}

@app.get("/users/list")
def get_users(db: Session = Depends(get_db)):
    return [{"id": u.id, "full_name": u.full_name, "role": u.role} for u in db.query(models.User).all()]

@app.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(404, "Диспетчер не найден")
    
    # Удаляем все смены этого диспетчера (каскадное удаление)
    db.query(models.PlannedShift).filter_by(user_id=user_id).delete()
    
    # Удаляем пользователя
    db.delete(user)
    db.commit()
    
    log_activity(user_id=1, action="delete_user", details=f"Удален диспетчер {user.full_name}", db=db)
    return {"message": f"Диспетчер {user.full_name} удален"}

# ==================== TRAINING & RATING ====================
@app.get("/questions/random")
def get_random_question(db: Session = Depends(get_db)):
    q = db.query(models.Question).order_by(func.random()).first()
    if not q: raise HTTPException(404, "Вопросы не найдены")
    opts = db.query(models.AnswerOption).filter_by(question_id=q.id).all()
    return {"id": q.id, "text": q.text, "options": [{"id": o.id, "text": o.option_text} for o in opts]}

@app.post("/attempts/submit")
def submit_attempt(payload: schemas.AttemptSubmit, db: Session = Depends(get_db)):
    q = db.get(models.Question, payload.question_id)
    if not q: raise HTTPException(404, "Вопрос не найден")
    correct_ids = {o.id for o in db.query(models.AnswerOption).filter_by(question_id=q.id, is_correct=True).all()}
    is_correct = set(payload.selected_options) == correct_ids
    earned = q.base_points if is_correct else (0 if not q.is_critical else -20)
    
    db.add(models.Attempt(session_id=payload.session_id, question_id=q.id, is_correct=is_correct, earned_points=earned))
    db.commit()
    sess = db.get(models.Session, payload.session_id)
    if not sess: raise HTTPException(404, "Сессия не найдена")
    sess.total_score += earned
    rating = db.query(models.RatingCache).filter_by(user_id=sess.user_id).first()
    if rating:
        rating.cumulative_score += earned
        db.commit()
    return {"is_correct": is_correct, "earned_points": earned, "explanation": q.explanation}

@app.get("/rating/leaderboard")
def get_leaderboard(db: Session = Depends(get_db)):
    results = db.query(models.RatingCache, models.User).join(models.User).all()
    return [{"user_id": r.user_id, "full_name": u.full_name, "cumulative_score": r.cumulative_score, "level": r.level, "department": u.department} for r, u in results]

# ==================== SHIFTS (OLD) ====================
@app.post("/shifts/plan")
def plan_shift(user_id: int, shift_date: str, start_time: str, end_time: str, db: Session = Depends(get_db)):
    db.add(models.PlannedShift(user_id=user_id, shift_date=date.fromisoformat(shift_date), start_time=time.fromisoformat(start_time), end_time=time.fromisoformat(end_time), shift_type="Д", status="planned"))
    db.commit()
    return {"message": "Ok"}

@app.get("/shifts/list")
def get_shifts(db: Session = Depends(get_db)):
    shifts = db.query(models.PlannedShift).order_by(models.PlannedShift.shift_date.desc()).all()
    return [{"id": s.id, "user_name": (db.get(models.User, s.user_id).full_name if db.get(models.User, s.user_id) else "?"), "date": s.shift_date.isoformat(), "start": s.start_time.strftime("%H:%M"), "end": s.end_time.strftime("%H:%M"), "status": s.status} for s in shifts]

# ==================== SCHEDULE GRID ====================
@app.get("/schedule/grid")
def get_schedule_grid(month: int = None, year: int = None, db: Session = Depends(get_db)):
    if not month or not year:
        today = date.today()
        month, year = today.month, today.year
    start_date = f"{year}-{month:02d}-01"
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    end_date = f"{next_year}-{next_month:02d}-01"

    users = db.query(models.User).all()
    shifts = db.query(models.PlannedShift).filter(models.PlannedShift.shift_date >= start_date, models.PlannedShift.shift_date < end_date).all()

    grid = []
    for user in users:
        user_shifts = {}
        for s in shifts:
            if s.user_id == user.id:
                user_shifts[s.shift_date.day] = {"id": s.id, "shift_type": s.shift_type or "Д", "status": s.status}
        completed = db.query(models.PlannedShift).filter(models.PlannedShift.user_id == user.id, models.PlannedShift.status.in_(["completed", "active"]), models.PlannedShift.shift_date >= start_date, models.PlannedShift.shift_date < end_date).count()
        grid.append({"user_id": user.id, "name": user.full_name, "shifts": user_shifts, "stats": {"this_month": completed}})
    return {"users": grid}

@app.post("/schedule/assign")
def assign_shift(user_id: int, shift_date: str, shift_type: str, is_admin: bool = False, db: Session = Depends(get_db)):
    if not is_admin: raise HTTPException(403, "Только администратор")
    try: d_date = date.fromisoformat(shift_date)
    except: raise HTTPException(400, "Неверный формат даты")
    if d_date < date.today(): raise HTTPException(400, "Нельзя назначать в прошлое")
    if db.query(models.PlannedShift).filter_by(user_id=user_id, shift_date=d_date).first():
        raise HTTPException(400, "Смена на эту дату уже существует")

    start_t, end_t = time(8,0), time(20,0)
    if shift_type == "Н": start_t, end_t = time(20,0), time(8,0)
    elif shift_type in ["ОТП", "НВ"]: start_t, end_t = time(0,0), time(0,0)

    db.add(models.PlannedShift(user_id=user_id, shift_date=d_date, shift_type=shift_type, start_time=start_t, end_time=end_t, status="planned"))
    db.commit()
    log_activity(user_id=user_id, action="assign_shift", details=f"Назначена {shift_type} для ID:{user_id} на {d_date}", db=db)
    return {"message": "Смена назначена"}

@app.post("/schedule/vacation")
def assign_vacation(user_id: int, start_date: str, days: int, is_admin: bool = False, db: Session = Depends(get_db)):
    if not is_admin: raise HTTPException(403, "Только админ")
    start_d = date.fromisoformat(start_date)
    added = 0
    for i in range(int(days)):
        cur = start_d + timedelta(days=i)
        if not db.query(models.PlannedShift).filter_by(user_id=user_id, shift_date=cur).first():
            db.add(models.PlannedShift(user_id=user_id, shift_date=cur, shift_type="ОТП", start_time=time(0,0), end_time=time(0,0), status="planned"))
            added += 1
    db.commit()
    return {"message": f"Добавлено {added} дней"}

@app.post("/schedule/checkin")
def checkin_shift(user_id: int, shift_date: str, db: Session = Depends(get_db)):
    d_date = date.fromisoformat(shift_date)
    shift = db.query(models.PlannedShift).filter_by(user_id=user_id, shift_date=d_date, status="planned").first()
    if not shift: raise HTTPException(404, "Смена не найдена")
    shift.status = "completed"
    db.commit()
    log_activity(user_id=user_id, action="checkin", details=f"Отметка на смену {d_date} (ID: {shift.id})", db=db)
    return {"message": "Отмечено"}

@app.delete("/schedule/delete/{shift_id}")
def delete_shift(shift_id: int, db: Session = Depends(get_db)):
    shift = db.get(models.PlannedShift, shift_id)
    if not shift: raise HTTPException(404, "Не найдено")
    user = db.get(models.User, shift.user_id)
    db.delete(shift)
    db.commit()
    log_activity(user_id=1, action="delete_shift", details=f"Удалена смена {user.full_name} на {shift.shift_date}", db=db)
    return {"message": "Удалено"}

# ==================== AUDIT & GBR ====================
@app.get("/audit/logs")
def get_audit_logs(limit: int = 100, db: Session = Depends(get_db)):
    logs = db.query(models.ActivityLog, models.User).join(models.User).order_by(models.ActivityLog.timestamp.desc()).limit(limit).all()
    return [{"id": log.id, "user_name": user.full_name, "action": log.action, "details": log.details, "timestamp": log.timestamp.isoformat()} for log, user in logs]

@app.get("/gbr/dashboard")
def get_gbr_dashboard(db: Session = Depends(get_db)):
    units = db.query(models.GBRUnit).all()
    counts = {"Город": 0, "Область": 0}
    for u in units:
        if u.status in ["active", "on_route"]: counts[u.route_type] += 1
    return {"counts": counts}