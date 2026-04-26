from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from database import Base, engine
from routes import task, ai
from background_tasks import start_scheduler, stop_scheduler

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Management API",
    version="1.0.0",
)

# Startup event - Start background scheduler
@app.on_event("startup")
def startup_event():
    start_scheduler()

# Shutdown event - Stop background scheduler
@app.on_event("shutdown")
def shutdown_event():
    stop_scheduler()

@app.get("/")
async def root():
    return {"message": "API is running"}

app.include_router(task.router, prefix="/tasks", tags=["Tasks"])
app.include_router(ai.router, prefix="/ai", tags=["AI Streaming"])

