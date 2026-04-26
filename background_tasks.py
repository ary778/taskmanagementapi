from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session
from database import SessionLocal
from models.task import Task
from schemas.task import TaskStatus
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def check_and_update_overdue_tasks():
    """
    Background job: Check for tasks with due_date in the past and status "To-Do".
    Update their status to "Overdue" and log a mock email notification.
    """
    db = SessionLocal()
    try:
        # Find tasks that are past due and still in "To-Do" status
        overdue_tasks = db.query(Task).filter(
            Task.due_date < datetime.now().date(),
            Task.status == TaskStatus.todo
        ).all()
        
        if not overdue_tasks:
            logger.info("✓ No overdue tasks found.")
            return
        
        for task in overdue_tasks:
            # Update status to Overdue
            task.status = TaskStatus.overdue
            db.add(task)
            
            # Log mock email notification
            send_mock_email_notification(task)
        
        db.commit()
        logger.info(f"✓ Updated {len(overdue_tasks)} task(s) to Overdue status.")
        
    except Exception as e:
        logger.error(f"✗ Error checking overdue tasks: {str(e)}")
        db.rollback()
    finally:
        db.close()


def send_mock_email_notification(task):
    """
    Mock email notification for overdue tasks.
    In production, this would send an actual email.
    """
    email_content = f"""
    ╔════════════════════════════════════════════════════════════════╗
    ║                     📧 EMAIL NOTIFICATION                      ║
    ╠════════════════════════════════════════════════════════════════╣
    ║ To: user@example.com                                           ║
    ║ Subject: Task Overdue - {task.title}                           ║
    ║ Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}          ║
    ╠════════════════════════════════════════════════════════════════╣
    ║                                                                ║
    ║ Hello,                                                         ║
    ║                                                                ║
    ║ This is a notification that your task is now overdue:         ║
    ║                                                                ║
    ║ Task ID: {task.id}                                             ║
    ║ Title: {task.title}                                            ║
    ║ Description: {task.description}                                ║
    ║ Due Date: {task.due_date}                                      ║
    ║ Days Overdue: {(datetime.now().date() - task.due_date).days}   ║
    ║                                                                ║
    ║ Please update this task as soon as possible.                  ║
    ║                                                                ║
    ║ Best regards,                                                 ║
    ║ Task Management System                                         ║
    ╚════════════════════════════════════════════════════════════════╝
    """
    logger.info(email_content)


def start_scheduler():
    """Start the background scheduler"""
    if not scheduler.running:
        # Run the check every minute (for testing), change to 3600 for production (hourly)
        scheduler.add_job(
            check_and_update_overdue_tasks,
            'interval',
            minutes=1,
            id='check_overdue_tasks',
            name='Check and update overdue tasks',
            replace_existing=True
        )
        scheduler.start()
        logger.info("✓ Background scheduler started. Checking for overdue tasks every minute...")


def stop_scheduler():
    """Stop the background scheduler"""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("✓ Background scheduler stopped.")
