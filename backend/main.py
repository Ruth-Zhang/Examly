
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.database import get_all_study_plans, create_tables, save_study_plan, update_task_completion, delete_study_plan
from pydantic import BaseModel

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

@app.delete("/api/study-plans/{plan_id}")
def remove_study_plan(plan_id: int):

    deleted = delete_study_plan(plan_id)

    if not deleted:
        return {"message": "Study plan not found"}

    return {
        "message": "Study plan deleted successfully",
        "plan_id": plan_id
    }
