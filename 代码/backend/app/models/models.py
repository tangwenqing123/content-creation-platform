"""数据模型"""
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import declarative_base
from datetime import datetime
import uuid
Base = declarative_base()

def gen_id():
    return str(uuid.uuid4())


class Task(Base):
    __tablename__ = "tasks"
    id = Column(String(36), primary_key=True, default=gen_id)
    user_id = Column(String(36), index=True)
    task_type = Column(String(20))  # text / image / video / edit
    status = Column(String(20), default="pending")  # pending/running/done/failed
    progress = Column(Integer, default=0)
    
    display_model = Column(String(100))  # 用户选的模型
    actual_model = Column(String(100))   # 实际执行的模型
    
    params = Column(JSON)
    result = Column(JSON)
    usage = Column(JSON)  # token消耗
    error_msg = Column(Text)
    
    language = Column(String(10), default="zh")
    estimated_cost = Column(Float, default=0)
    actual_cost = Column(Float, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)


class ModelRoute(Base):
    __tablename__ = "model_routes"
    id = Column(String(36), primary_key=True, default=gen_id)
    display_model = Column(String(100))   # 用户看到的
    actual_model = Column(String(100))    # 实际执行的
    task_type = Column(String(20))
    language = Column(String(10), default="*")
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
