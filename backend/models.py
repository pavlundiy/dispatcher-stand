from sqlalchemy import Column, Integer, String, Boolean, Float, Text, DateTime, ForeignKey, JSON, UniqueConstraint, Date, Time
from sqlalchemy.sql import func
try:
    from .database import Base
except ImportError:
    from database import Base
    
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    login = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String)
    role = Column(String, default="trainee")
    department = Column(String)
    created_at = Column(DateTime, server_default=func.now())

class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True)
    regulation_code = Column(String, index=True)
    type = Column(String, default="single")
    text = Column(Text, nullable=False)
    difficulty = Column(Integer, default=3)
    base_points = Column(Float, default=10.0)
    is_critical = Column(Boolean, default=False)
    explanation = Column(Text, nullable=True)

class AnswerOption(Base):
    __tablename__ = "answer_options"
    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    option_text = Column(Text, nullable=False)
    is_correct = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

class Session(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String, default="active")
    started_at = Column(DateTime, server_default=func.now())
    total_score = Column(Float, default=0.0)

class Attempt(Base):
    __tablename__ = "attempts"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    selected_options = Column(JSON, nullable=True)
    is_correct = Column(Boolean, default=False)
    earned_points = Column(Float, default=0.0)
    time_spent_sec = Column(Integer, nullable=True)
    answered_at = Column(DateTime, server_default=func.now())

class RatingCache(Base):
    __tablename__ = "rating_cache"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    cumulative_score = Column(Float, default=0.0)
    level = Column(String, default="Стажёр")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class GBRUnit(Base):
    __tablename__ = "gbr_units"
    id = Column(Integer, primary_key=True, index=True)
    callsign = Column(String, unique=True, nullable=False)  # "ГБР-05"
    route_type = Column(String, nullable=False)             # "Город" / "Область"
    status = Column(String, default="off_duty")             # active, on_route, replacing, off_duty, maintenance
    replaces_callsign = Column(String, nullable=True)       # кого заменяет
    vehicle_plate = Column(String, nullable=True)           # госномер
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class GBRLog(Base):
    __tablename__ = "gbr_logs"
    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("gbr_units.id"))
    action = Column(String)                                 # status_change, route_change, substitution
    old_value = Column(String, nullable=True)
    new_value = Column(String, nullable=True)
    performed_by = Column(Integer, ForeignKey("users.id"))
    timestamp = Column(DateTime, server_default=func.now())

class PlannedShift(Base):
    __tablename__ = "planned_shifts"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    shift_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    shift_type = Column(String, default="Д")  # Д, Н, Д/Н, Н/Д
    status = Column(String, default="planned")  # planned, active, completed
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String, nullable=False)  # "checkin", "assign_shift", "delete_shift"
    details = Column(String, nullable=True)  # Дополнительная информация
    timestamp = Column(DateTime, server_default=func.now())
    ip_address = Column(String, nullable=True)