# backend/app/db/models.py
from sqlalchemy import Column, String, Text, DateTime
from datetime import datetime
from app.db.session import Base

class User(Base):
    __tablename__ = "users"
    id = Column(String(50), primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    hashed_password = Column(String(255))
    role = Column(String(20), default="inspector") # 👈 新增：默认是执法员(inspector)，大队长是(captain)

class Case(Base):
    __tablename__ = "cases"
    
    id = Column(String(50), primary_key=True, index=True)
    task = Column(Text)
    status = Column(String(20), default="processing")
    doc_path = Column(String(255))
    # 👈 确保这里使用了已导入的 DateTime
    created_at = Column(DateTime, default=datetime.now) 