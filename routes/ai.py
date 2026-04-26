from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
from models.task import Task
from schemas.task import AITaskRequest, TaskStatus
from openai import OpenAI
import os
import json

router = APIRouter()

# Initialize Groq client using OpenAI SDK
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set")

client = OpenAI(
    api_key=groq_api_key,
    base_url="https://api.groq.com/openai/v1",
)


@router.post("/stream")
async def stream_ai_response(request: AITaskRequest, db: Session = Depends(get_db)):
    """
    Stream AI-generated response for a complex task.
    Breaks down the solution into actionable steps and creates individual tasks for each.
    """
    
    async def generate_stream():
        """Generator function to stream tokens"""
        full_response = ""
        
        try:
            # Call Groq API with streaming - ask for numbered steps
            stream = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "user",
                        "content": f"Task: {request.title}\n\nDescription: {request.description}\n\nProvide a detailed solution or plan for this task. Format your response as numbered steps (1., 2., 3., etc.). Each step should be concise and actionable."
                    }
                ],
                max_tokens=2048,
                temperature=0.7,
                stream=True
            )
            
            # Stream tokens to client
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    text_chunk = chunk.choices[0].delta.content
                    full_response += text_chunk
                    # Send as SSE format
                    yield f"data: {json.dumps({'token': text_chunk})}\n\n"
            
            # Parse steps from the response
            steps = extract_steps_from_response(full_response)
            
            # Print steps to console
            print(f"\n{'='*60}")
            print(f"Task: {request.title}")
            print(f"{'='*60}")
            for i, step in enumerate(steps, 1):
                print(f"{i}. {step}")
            print(f"{'='*60}\n")
            
            # Create individual tasks for each step
            created_task_ids = []
            for step in steps:
                # Extract short title (text before colon or first 80 chars)
                short_title = step.split(':')[0].replace('**', '').strip()
                if len(short_title) > 80:
                    short_title = short_title[:77] + "..."
                
                db_task = Task(
                    title=short_title,
                    description=step,  # Full step text
                    due_date=None,
                    status=TaskStatus.todo,
                    ai_response=full_response  # Store full AI response for reference
                )
                db.add(db_task)
                db.commit()
                db.refresh(db_task)
                created_task_ids.append(db_task.id)
            
            # Send completion signal with all created tasks
            completion_data = {
                'status': 'complete',
                'steps': steps,
                'task_ids': created_task_ids,
                'message': f'Created {len(steps)} tasks from the AI-generated steps'
            }
            yield f"data: {json.dumps(completion_data)}\n\n"
            
        except Exception as e:
            print(f"Error: {str(e)}")
            error_data = {'error': str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(generate_stream(), media_type="text/event-stream")


def extract_steps_from_response(response: str) -> list:
    """
    Extract numbered steps from the AI response.
    Looks for patterns like "1. ", "2. ", etc.
    """
    import re
    
    # Find all lines that start with a number followed by a period
    pattern = r'^\s*\d+\.\s+(.+?)$'
    matches = re.findall(pattern, response, re.MULTILINE)
    
    if matches:
        return matches
    
    # Fallback: split by newline and filter non-empty lines
    lines = [line.strip() for line in response.split('\n') if line.strip()]
    return lines[:10]  # Return first 10 non-empty lines as steps


@router.post("/generate-for-task/{task_id}")
async def generate_ai_response_for_task(task_id: int, db: Session = Depends(get_db)):
    """
    Generate and stream AI response for an existing task.
    Breaks down the solution into actionable steps and creates subtasks.
    """
    # Get the task
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    async def generate_stream():
        """Generator function to stream tokens"""
        full_response = ""
        
        try:
            stream = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "user",
                        "content": f"Task: {db_task.title}\n\nDescription: {db_task.description}\n\nProvide a detailed solution or plan for this task. Format your response as numbered steps (1., 2., 3., etc.). Each step should be concise and actionable."
                    }
                ],
                max_tokens=2048,
                temperature=0.7,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    text_chunk = chunk.choices[0].delta.content
                    full_response += text_chunk
                    yield f"data: {json.dumps({'token': text_chunk})}\n\n"
            
            # Parse steps from the response
            steps = extract_steps_from_response(full_response)
            
            # Save the full response to the original task
            db_task.ai_response = full_response
            db.commit()
            
            # Print steps to console
            print(f"\n{'='*60}")
            print(f"Task: {db_task.title}")
            print(f"{'='*60}")
            for i, step in enumerate(steps, 1):
                print(f"{i}. {step}")
            print(f"{'='*60}\n")
            
            # Create individual subtasks for each step
            created_task_ids = []
            for step in steps:
                # Extract short title (text before colon or first 80 chars)
                short_title = step.split(':')[0].replace('**', '').strip()
                if len(short_title) > 80:
                    short_title = short_title[:77] + "..."
                
                subtask = Task(
                    title=short_title,
                    description=step,  # Full step text
                    due_date=None,
                    status=TaskStatus.todo,
                    ai_response=full_response  # Store full AI response for reference
                )
                db.add(subtask)
                db.commit()
                db.refresh(subtask)
                created_task_ids.append(subtask.id)
            
            # Send completion signal with all created subtasks
            completion_data = {
                'status': 'complete',
                'task_id': db_task.id,
                'steps': steps,
                'subtask_ids': created_task_ids,
                'message': f'Created {len(steps)} subtasks from the AI-generated steps'
            }
            yield f"data: {json.dumps(completion_data)}\n\n"
            
        except Exception as e:
            print(f"Error: {str(e)}")
            error_data = {'error': str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(generate_stream(), media_type="text/event-stream")
