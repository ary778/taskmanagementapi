from sqlalchemy import Column, Integer, String, Date, Enum, Text
from database import Base
from schemas.task import TaskStatus

class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(500), nullable=False)
    due_date = Column(Date, nullable=True)  # Allow NULL for AI-generated tasks
    status = Column(Enum(TaskStatus, native_enum=False), nullable=False)
    ai_response = Column(Text, nullable=True)  # Stores the AI-generated response
