from pydantic import BaseModel, Field, field_validator
from pydantic import ConfigDict
from datetime import date
from typing import Optional
from enum import Enum

#For Status Validation
class TaskStatus(str,Enum):
    todo="To-Do"
    in_progress="In Progress"
    done="Done"
    overdue="Overdue"

#Base Schema for Task Creation and Update
class TaskBase(BaseModel):
    title: str = Field(...,min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=500)
    due_date: date
    status: TaskStatus 
    
#Create schema
class TaskCreate(TaskBase):
    @field_validator('due_date')
    @classmethod
    def due_date_must_be_future(cls, v):
        if v < date.today():
            raise ValueError('Due date cannot be in the past. Please select today or a future date.')
        return v

#Update schema
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, min_length=1, max_length=500)
    due_date: Optional[date] = None
    status: Optional[TaskStatus] = None
    
    @field_validator('due_date')
    @classmethod
    def due_date_must_be_future(cls, v):
        if v is not None and v < date.today():
            raise ValueError('Due date cannot be in the past. Please select today or a future date.')
        return v

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    due_date: Optional[date] = None
    status: TaskStatus
    ai_response: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

# AI Task Request Schema
class AITaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)


    
