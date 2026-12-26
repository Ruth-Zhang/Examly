
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.database import (
    add_study_task,
    create_tables,
    delete_study_plan,
    delete_study_task,
    get_all_study_plans,
    rename_study_plan,
    save_study_plan,
    update_study_task_schedule,
    update_task_completion,
    update_task_title,
)
from pydantic import BaseModel, Field

# Create our FastAPI application
app = FastAPI(
    title="Examly API",
    description="Backend for the Examly study planner",
    version="1.0.0"
)
create_tables()

class StudyTask(BaseModel):
    title: str
    date: str
    completed: bool
    hours: int


class StudyPlan(BaseModel):
    exam_name: str
    exam_date: str
    study_hours: int
    tasks: list[StudyTask]

class TaskUpdate(BaseModel):
    completed: bool

class TaskTitleUpdate(BaseModel):
    title: str

class NewTask(BaseModel):
    title: str
    date: str
    hours: int

class TaskScheduleUpdate(BaseModel):
    date: date
    hours: int = Field(ge=1, le=24)

class StudyPlanRename(BaseModel):
    exam_name: str

# Find the frontend folder
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

# Make CSS and JavaScript files accessible
app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)

# Display the homepage
@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

@app.get("/api/study-plans")
def read_study_plans():
    plans = get_all_study_plans()
    return plans

@app.post("/api/study-plans")
def create_new_study_plan(study_plan: StudyPlan):

    plan_id = save_study_plan(
        study_plan.exam_name,
        study_plan.exam_date,
        study_plan.study_hours,
        [task.model_dump() for task in study_plan.tasks]
    )

    return {
        "message": "Study plan created successfully",
        "plan_id": plan_id
    }

@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, task_update: TaskUpdate):

    updated = update_task_completion(
        task_id,
        task_update.completed
    )

    if not updated:
        return {"message": "Task not found"}

    return {
        "message": "Task updated successfully",
        "task_id": task_id,
        "completed": task_update.completed
    }


@app.put("/api/tasks/{task_id}/title")
def update_task_name(task_id: int, task_update: TaskTitleUpdate):

    # Remove unnecessary spaces
    new_title = task_update.title.strip()

    # Make sure the title is not empty
    if not new_title:
        raise HTTPException(status_code=422, detail="Task title cannot be empty")

    # Update the title in the database
    updated = update_task_title(task_id, new_title)

    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "message": "Task title updated successfully",
        "task_id": task_id,
        "title": new_title
    }


@app.put("/api/tasks/{task_id}/schedule")
def update_task_schedule(task_id: int, task_update: TaskScheduleUpdate):
    updated = update_study_task_schedule(
        task_id,
        task_update.date.isoformat(),
        task_update.hours
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "message": "Task schedule updated successfully",
        "task_id": task_id,
        "date": task_update.date.isoformat(),
        "hours": task_update.hours
    }


@app.put("/api/study-plans/{plan_id}")
def rename_plan(plan_id: int, plan_update: StudyPlanRename):
    exam_name = plan_update.exam_name.strip()

    if not exam_name:
        raise HTTPException(status_code=422, detail="Exam name cannot be empty")

    updated = rename_study_plan(plan_id, exam_name)

    if not updated:
        raise HTTPException(status_code=404, detail="Study plan not found")

    return {
        "message": "Study plan renamed successfully",
        "plan_id": plan_id,
        "exam_name": exam_name
    }


@app.post("/api/study-plans/{plan_id}/tasks")
def create_new_task(plan_id: int, task: NewTask):

    # Remove unnecessary spaces from the title
    title = task.title.strip()

    # Validate the task title
    if not title:
        return {"message": "Task title cannot be empty"}

    # Validate the number of study hours
    if task.hours < 1 or task.hours > 24:
        return {"message": "Study hours must be between 1 and 24"}

    # Save the task in the database
    task_id = add_study_task(
        plan_id,
        title,
        task.date,
        task.hours
    )

    return {
        "message": "Task added successfully",
        "task_id": task_id
    }


@app.delete("/api/tasks/{task_id}")
def remove_study_task(task_id: int):

    # Delete the task from the database
    deleted = delete_study_task(task_id)

    # Check whether the task existed
    if not deleted:
        return {"message": "Task not found"}

    return {
        "message": "Task deleted successfully",
        "task_id": task_id
    }

@app.delete("/api/study-plans/{plan_id}")
def remove_study_plan(plan_id: int):

    deleted = delete_study_plan(plan_id)

    if not deleted:
        return {"message": "Study plan not found"}

    return {
        "message": "Study plan deleted successfully",
        "plan_id": plan_id
    }
