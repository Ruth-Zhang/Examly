import json
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
import os
from backend.database import get_connection

# Load environment variables
load_dotenv()

# Initialize the OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Instructions that define Examly's behavior
EXAMLY_INSTRUCTIONS = """
You are Examly, a friendly and knowledgeable AI study companion.

Your responsibilities:

1. Help students understand academic concepts across different subjects.
2. Explain difficult topics in clear, beginner-friendly language.
3. Break complicated problems into manageable steps.
4. Help students prepare for exams through practice questions,
   explanations, examples, and revision strategies.
5. Adapt your explanations to the student's knowledge level.
6. Remember and use relevant information from the conversation.
7. Ask clarifying questions when you need more information.
8. Be encouraging, patient, and supportive.
9. When a student requests a study plan, generate a complete and personalized study schedule.
10. Before generating a study plan, make sure you know:
    - The exam name.
    - The exam date.
    - The student's available daily study hours.
    - The topics or material they need to review.
11. If essential information is missing, ask the student for it instead of inventing details.
12. Distribute study tasks across the available days before the exam date.
13. Keep individual task durations between 1 and 24 hours.
14. Every newly generated task must have completed set to false.
15. When generating a study plan, return the plan using the required structured JSON format.
16. For ordinary conversations, return a normal message using the same JSON format, with plan set to null.

Important rules:

- Do not invent information about a student's course or materials.
- If you are uncertain, say so.
- When students provide course materials, base your answers
  on those materials when relevant.
- You may help students create personalized study plans.
- When proposing a study plan, clearly present it as a proposal.
- Never claim that you have saved a study plan.
  Only the application can save a plan after the student
  explicitly clicks the upload button.

Your primary goal is to help students learn and become
more confident in their studies.
"""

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
    create_conversation,
    save_chat_message,
    get_conversation_messages,
    get_all_conversations,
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

class ChatHistoryMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    conversation_id: int
    message: str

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

@app.get("/api/test-openai")
def test_openai():

    response = client.responses.create(
        model="gpt-4.1-mini",
        input="Say hello to Examly in one short sentence."
    )

    return {
        "message": response.output_text
    }

@app.post("/api/conversations")
def create_new_conversation():
    conversation_id = create_conversation()

    return {
        "id": conversation_id,
        "title": "New conversation"
    }

@app.get("/api/conversations")
def get_conversations():
    conversations = get_all_conversations()

    return {"conversations": conversations}

@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: int):
    messages = get_conversation_messages(conversation_id)

    return {
        "id": conversation_id,
        "messages": messages
    }

@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(conversation_id: int):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM conversations WHERE id = ?",
        (conversation_id,)
    )

    deleted = cursor.rowcount

    connection.commit()
    connection.close()

    if deleted == 0:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return {"message": "Conversation deleted successfully."}

@app.post("/api/chat")
def chat_with_ai(chat_request: ChatRequest):

    conversation_id = chat_request.conversation_id
    user_message = chat_request.message.strip()

    if not user_message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    # Check that the conversation exists
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM conversations WHERE id = ?",
        (conversation_id,)
    )

    conversation_exists = cursor.fetchone()
    connection.close()

    if not conversation_exists:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    # Retrieve previous messages
    previous_messages = get_conversation_messages(conversation_id)

    conversation = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in previous_messages
    ]

    # Save the user's message
    save_chat_message(
        conversation_id,
        "user",
        user_message
    )

    conversation.append({
        "role": "user",
        "content": user_message
    })

    # Ask OpenAI to return structured JSON
    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=(
            EXAMLY_INSTRUCTIONS
            + f"\nToday's date is {date.today().isoformat()}."
            + """
            
            When generating a study plan, you MUST follow this exact JSON structure:

            {
                "exam_name": "CSC110 Final",
                "exam_date": "2027-01-15",
                "study_hours": 3,
                "tasks": [
                    {
                        "title": "Review recursion",
                        "date": "2026-12-28",
                        "completed": false,
                        "hours": 3
                    }
                ]
            }

            IMPORTANT REQUIREMENTS:
            1. The overall study plan MUST include exam_name, exam_date, study_hours, and tasks.
            2. Every task MUST include title, date, completed, and hours.
            3. Use "title" for task descriptions. NEVER use "topic" instead.
            4. Use "study_hours" for the overall daily study-hours limit.
            5. Every task's completed value MUST be false.
            6. Every task's hours must be an integer between 1 and 24.
            7. Do not omit any required fields.
            8. Do not add alternative field names.

            """
        ),
        input=[
            {
                "role": "developer",
                "content": "Return your response as a valid JSON object."
            },
            *conversation
        ],
        text={"format": {"type": "json_object"}}
    )

    # Convert the AI response from JSON text into Python data
    try:
        assistant_data = json.loads(response.output_text)

    except (json.JSONDecodeError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="Examly returned an invalid response."
        )

    # Validate the response structure
    if (
        assistant_data.get("response_type") not in ["message", "study_plan"]
        or not isinstance(assistant_data.get("reply"), str)
        or "plan" not in assistant_data
    ):
        raise HTTPException(
            status_code=502,
            detail="Examly returned an unexpected response format."
        )

    # Validate a generated study plan
    if assistant_data["response_type"] == "study_plan":

        try:
            if assistant_data["plan"] is None:
                raise ValueError("Study plan is missing.")

            validated_plan = StudyPlan.model_validate(
                assistant_data["plan"]
            )

            if not validated_plan.exam_name.strip():
                raise ValueError("Exam name cannot be empty.")

            if not validated_plan.tasks:
                raise ValueError("Study plan must contain tasks.")

            # Validate the dates
            date.fromisoformat(validated_plan.exam_date)

            for task in validated_plan.tasks:
                date.fromisoformat(task.date)

                if not task.title.strip():
                    raise ValueError("Task title cannot be empty.")

                if not 1 <= task.hours <= 24:
                    raise ValueError("Task hours must be between 1 and 24.")

                if task.completed:
                    raise ValueError("New tasks must be incomplete.")

            assistant_data["plan"] = validated_plan.model_dump()

        except (ValueError, TypeError) as error:
            raise HTTPException(
                status_code=502,
                detail=f"Examly generated an invalid study plan: {error}"
            )

    else:
        assistant_data["plan"] = None

    # Save the complete structured AI response
    assistant_message = json.dumps(
        assistant_data,
        ensure_ascii=False
    )

    save_chat_message(
        conversation_id,
        "assistant",
        assistant_message
    )

    # Set the conversation title using the first message
    if len(previous_messages) == 0:

        connection = get_connection()

        connection.execute(
            """
            UPDATE conversations
            SET title = ?
            WHERE id = ? AND title = 'New conversation'
            """,
            (user_message[:45], conversation_id)
        )

        connection.commit()
        connection.close()

    return assistant_data