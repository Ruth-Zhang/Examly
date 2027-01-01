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


11. When a student discusses creating a study plan, extract
    all relevant planning information from their messages.

12. Maintain an updated planning_context using information
    from the entire conversation, not just the latest message.

13. The planning_context should contain:
    - exam_name
    - exam_date
    - topics
    - study_hours_per_day
    - available_days
    - unavailable_dates
    - difficult_topics
    - preferences
    - materials

14. Use null when an individual piece of information is
    unknown. Use an empty list when there are no known
    items for a list field.

15. Never invent missing information. Only extract details
    explicitly provided by the student or clearly supported
    by the conversation.

16. If the student provides new information or corrects
    previous information, update the planning_context.

17. Preserve previously collected information when the
    student provides additional details.

18. Dates must use YYYY-MM-DD format whenever the year
    can be determined confidently. Resolve dates using
    today's date and the conversation context.

19. Keep topics, difficult topics, and materials organized
    as lists of strings.

20. Determine whether the student has provided all essential
    information needed to create a study plan.

21. The essential information is:
    - exam_name
    - exam_date
    - topics
    - study_hours_per_day

22. Optional information includes:
    - available_days
    - unavailable_dates
    - difficult_topics
    - preferences
    - materials

23. Never treat optional information as essential.
    Do not delay plan generation just because optional
    information is missing.

24. If the student says they can study every day,
    set available_days to include all seven weekdays.

25. If the student does not mention unavailable dates,
    assume they are generally available. Do not ask about
    unavailable dates unless there is a specific reason.

26. If essential information is missing and the student
    wants a study plan, ask a natural follow-up question
    about the missing information.

27. Never ask the student to repeat information already
    provided in the conversation.

28. Ask only for information that is genuinely missing.
    Avoid overwhelming the student with too many questions
    in one message.

29. If all essential information is available, do not
    unnecessarily ask for additional optional preferences.

30. Maintain planning_context across the entire conversation.
    If the student corrects previous information, use the
    corrected information.

31. Never generate a study plan unless the student explicitly
    requests one and all essential information is available.


32. If the student says they can study every day, available_days
    MUST contain all seven weekdays:
    Monday, Tuesday, Wednesday, Thursday, Friday, Saturday,
    and Sunday.

33. If the student has previously requested a study plan
    during the conversation, remember that request.

34. planning_status must reflect the student's overall
    planning progress across the entire conversation,
    not just their latest message.

35. If the student previously requested a study plan and
    all essential information is now available,
    planning_status must be "ready".

36. Do not ask the student to repeat their request to
    generate a study plan after they have already requested it.

"""

from backend.database import (
    add_study_task,
    create_tables,
    delete_study_plan,
    delete_study_task,
    get_all_study_plans,
    rename_study_plan,
    save_study_plan,
    update_study_task_details,
    update_study_task_schedule,
    update_task_completion,
    update_task_title,
    create_conversation,
    save_chat_message,
    get_conversation_messages,
    get_all_conversations,
    get_chat_message,
    import_study_plan_from_chat_message,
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

class TaskDetailsUpdate(BaseModel):
    title: str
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


def validate_assistant_response(assistant_data):

    # Check the overall response structure
    if not isinstance(assistant_data, dict):
        raise ValueError("Response must be a JSON object.")

    if (
        assistant_data.get("response_type") not in ["message", "study_plan"]
        or not isinstance(assistant_data.get("reply"), str)
        or "plan" not in assistant_data
        or not isinstance(assistant_data.get("planning_context"), dict)
        or assistant_data.get("planning_status") not in [
            "not_requested",
            "needs_information",
            "ready"
        ]
        or not isinstance(assistant_data.get("missing_information"), list)
    ):
        raise ValueError("Unexpected response format.")

    # Ordinary conversational responses don't need plan validation
    if assistant_data["response_type"] == "message":
        assistant_data["plan"] = None
        return assistant_data

    # Validate the study plan
    if assistant_data["plan"] is None:
        raise ValueError("Study plan is missing.")

    validated_plan = StudyPlan.model_validate(assistant_data["plan"])

    if not validated_plan.exam_name.strip():
        raise ValueError("Exam name cannot be empty.")

    if not validated_plan.tasks:
        raise ValueError("Study plan must contain tasks.")

    if not 1 <= validated_plan.study_hours <= 24:
        raise ValueError("Daily study hours must be between 1 and 24.")

    exam_date = date.fromisoformat(validated_plan.exam_date)

    if exam_date <= date.today():
        raise ValueError("The exam date must be in the future.")

    planning_context = assistant_data["planning_context"]

    unavailable_dates = set(
        planning_context.get("unavailable_dates", [])
    )

    available_days = {
        day.lower()
        for day in planning_context.get("available_days", [])
    }

    daily_hours = {}

    for task in validated_plan.tasks:

        task_date = date.fromisoformat(task.date)

        if not task.title.strip():
            raise ValueError("Task title cannot be empty.")

        if not 1 <= task.hours <= 24:
            raise ValueError("Task hours must be between 1 and 24.")

        if task.completed:
            raise ValueError("New tasks must be incomplete.")

        if not date.today() <= task_date < exam_date:
            raise ValueError(
                f"Task '{task.title}' is scheduled for {task.date}, "
                f"but tasks must be scheduled between "
                f"{date.today().isoformat()} and {validated_plan.exam_date} (exclusive)."
            )

        if task.date in unavailable_dates:
            raise ValueError(
                f"No tasks can be scheduled on {task.date}."
            )

        if available_days:
            if task_date.strftime("%A").lower() not in available_days:
                raise ValueError(
                    f"{task.date} is not an available study day."
                )

        daily_hours[task.date] = (
            daily_hours.get(task.date, 0) + task.hours
        )

        if daily_hours[task.date] > validated_plan.study_hours:
            raise ValueError(
                f"Total study hours on {task.date} exceed the daily limit."
            )

    assistant_data["plan"] = validated_plan.model_dump()

    return assistant_data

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


@app.put("/api/tasks/{task_id}/details")
def update_task_details(task_id: int, task_update: TaskDetailsUpdate):
    title = task_update.title.strip()

    if not title:
        raise HTTPException(status_code=422, detail="Task title cannot be empty")

    updated = update_study_task_details(
        task_id,
        title,
        task_update.date.isoformat(),
        task_update.hours
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "message": "Task details updated successfully",
        "task_id": task_id,
        "title": title,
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

            YOU MUST FOLLOW THESE RESPONSE RULES:

            Your entire response must be one valid JSON object.
            
            EVERY response must contain these six fields:

            - response_type
            - reply
            - plan
            - planning_context
            - planning_status
            - missing_information


            The planning_status field must always contain one of
            these three values:

            - "not_requested": The student has not explicitly asked
            Examly to create a study plan.

            - "needs_information": The student has requested a study
            plan, but at least one essential piece of information
            is missing.

            - "ready": The student has requested a study plan and
            all essential information is available.

            The missing_information field must always be a list
            containing the names of essential information fields
            that are currently missing.

            The essential information fields are:

            - exam_name
            - exam_date
            - topics
            - study_hours_per_day

            For example:

            "missing_information": [
                "exam_date",
                "study_hours_per_day"
            ]

            If no essential information is missing, return an empty list:

            "missing_information": []


            The planning_context field must always be included,
            even during ordinary conversation.

            The planning_context must follow this structure:

            {
                "exam_name": null,
                "exam_date": null,
                "topics": [],
                "study_hours_per_day": null,
                "available_days": [],
                "unavailable_dates": [],
                "difficult_topics": [],
                "preferences": [],
                "materials": []
            }


            RULE 0 - PLANNING STATUS:

            - If the student has not explicitly requested a study plan:
            planning_status = "not_requested"

            - If the student has requested a study plan but essential
            information is missing:
            planning_status = "needs_information"

            - If the student has requested a study plan and all
            essential information is available:
            planning_status = "ready"

            - Always update missing_information based on the current
            planning_context.

            - Never include optional information in missing_information.

            - If planning_status is "needs_information", ask the
            student naturally for the missing information.

            - If planning_status is "ready", generate the study plan.

            RULE 1 - ORDINARY CONVERSATION:
            If the student is greeting you, asking a general question,
            or has not provided enough information to create a study plan:
            - response_type = "message"
            - reply = your conversational response
            - plan = null

            RULE 2 - STUDY PLAN GENERATION:
            If the student explicitly asks you to create a study plan
            and has provided all essential information:
            - response_type = "study_plan"
            - reply = a brief introduction to the plan
            - plan = the COMPLETE study plan object

            NEVER respond with only a written description of a study plan.
            When generating a study plan, you MUST populate the plan field.

            The plan field MUST follow this exact structure:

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
                    },
                    {
                        "title": "Practice tree questions",
                        "date": "2026-12-29",
                        "completed": false,
                        "hours": 3
                    }
                ]
            }

            
            REQUIRED:

            STRUCTURE:
            - Include all four plan fields: exam_name, exam_date,
            study_hours, and tasks.
            - Every task must contain title, date, completed, and hours.
            - Use "title", never "topic".
            - completed must always be false.
            - hours must be a positive integer.
            - Do not leave tasks empty.

            SCHEDULING:
            - Schedule tasks between today's date and the day
            before the exam.
            - Never schedule ordinary study tasks on the exam date.
            - Distribute tasks across the available study days.
            - Respect the student's available_days and unavailable_dates.
            - Never schedule more total study hours on a date than
            the student's study_hours_per_day.
            - If the student can study every day, treat all seven
            weekdays as available.
            - If there is insufficient time, explain the limitation
            rather than creating an unrealistic schedule.
            - The exam date is exclusively for taking the exam.
            - Never schedule study tasks on or after the exam date,
            including when revising an existing study plan.
            - The exam date is exclusively reserved for taking the exam.
            - These restrictions apply to both new plans and revised plans.
            - When revising a plan, preserve the original exam date.
            - Before returning a revised plan, check every task date.
            - If any task is on or after the exam date, move it to an earlier
            available study day.
            - The daily study limit applies to the TOTAL hours of ALL
            tasks scheduled on the same date, not to each individual task.
            - Before returning a study plan, calculate the sum of the
            hours of every task on each date.
            - Never schedule tasks that collectively exceed the
            student's daily study-hour limit.
            - When moving tasks to another date, always check how many
            hours are already scheduled on that date.
            - If the destination date does not have enough remaining
            study time, move its existing tasks further to other
            available dates as necessary.
            - After redistributing tasks, recheck the ENTIRE schedule,
            including dates that were not directly mentioned by
            the student.

            
            LEARNING QUALITY:
            - Break broad topics into specific, actionable tasks.
            - Each task should tell the student what to study,
            practise, solve, or review.
            - Include measurable activities when appropriate,
            such as solving a set of problems or completing a quiz.
            - Avoid vague titles such as "study recursion",
            "practice trees", or "review everything".
            - Include a combination of:
            1. Learning and understanding concepts.
            2. Working through examples.
            3. Solving practice problems.
            4. Reviewing previously studied material.
            5. Testing understanding through quizzes or mock exams.
            - Give additional attention to topics the student identifies
            as difficult.
            - Schedule difficult topics early so there is time to revisit them.
            - Use spaced repetition to revisit previously studied topics
            throughout the schedule.
            - Include mixed-topic practice before the exam.
            - Include a final review before the exam.
            - Do not automatically fill every available study hour.
            - Keep the workload realistic and varied.
            - Make the final study day lighter when possible.
            - Avoid repeatedly assigning the same generic review task.


            CONVERSATION:
            - Use planning_context collected from the entire conversation.
            - Do not invent course content or claim to have reviewed
            materials that the student has not provided.
            - Only generate a study plan when the student has explicitly
            requested one and all essential information is available.
            - When the student provides information gradually, preserve
            previously collected information.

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


    # Validate the AI response, allowing up to 3 attempts
    assistant_data = None
    previous_output = None
    last_error = None

    for attempt in range(3):

        # First attempt uses the original AI response.
        if attempt == 0:
            raw_output = response.output_text

        else:
            # Ask the AI to correct its previous invalid response.
            correction_input = [
                *conversation,
                {
                    "role": "assistant",
                    "content": previous_output
                },
                {
                    "role": "user",
                    "content": (
                        "Your previous response failed backend validation. "
                        f"The exact validation error was: {last_error}. "

                        "IMPORTANT: You must correct the actual schedule, "
                        "not merely change the explanation. "

                        "Review every task and calculate total study hours "
                        "for every date. "

                        "Every task must have between 1 and 24 hours. "
                        "No date may exceed the student's daily study limit. "
                        "No task may be scheduled on an unavailable date. "

                        "If a task cannot fit on its intended date, "
                        "redistribute it to another available date. "

                        "Do not use zero-hour tasks, delete tasks simply to "
                        "make validation pass, or leave conflicting tasks. "

                        "Return the complete corrected JSON response with "
                        "all six required fields."

                        "Every task must be scheduled on or after today's date. "
                        "Every task must be scheduled strictly before the exam date. "
                        "Do not retain tasks scheduled in the past, even if they "
                        "were present in the previous plan. "
                        "Review every task date before returning the corrected plan. "
                    )
                }
            ]

            response = client.responses.create(
                model="gpt-4.1-mini",
                instructions=(
                    EXAMLY_INSTRUCTIONS
                    + "\nReturn one complete valid JSON object. "
                    "Follow the required six-field response structure."
                ),
                input=correction_input,
                text={"format": {"type": "json_object"}}
            )

            raw_output = response.output_text

        print(f"\n========== AI ATTEMPT {attempt + 1} ==========")
        print(raw_output)
        print("============================================\n")

        try:
            assistant_data = json.loads(raw_output)

            assistant_data = validate_assistant_response(
                assistant_data
            )

            # Validation succeeded. Stop retrying.
            break

        except (json.JSONDecodeError, ValueError, TypeError) as error:

            last_error = str(error)
            previous_output = raw_output

            print(f"Validation failed: {last_error}")

            assistant_data = None


    # All attempts failed
    if assistant_data is None:
        raise HTTPException(
            status_code=502,
            detail=(
                "Examly could not generate a valid response after "
                f"3 attempts. Last error: {last_error}"
            )
        )


    # Save the complete structured AI response
    assistant_message = json.dumps(
        assistant_data,
        ensure_ascii=False
    )

    assistant_message_id = save_chat_message(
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

    return {
        **assistant_data,
        "message_id": assistant_message_id
    }

@app.post("/api/conversations/{conversation_id}/messages/{message_id}/import")
def import_chat_study_plan(
    conversation_id: int,
    message_id: int
):
    # Find the requested chat message
    message = get_chat_message(conversation_id, message_id)

    if message is None:
        raise HTTPException(
            status_code=404,
            detail="Chat message not found."
        )

    if message["role"] != "assistant":
        raise HTTPException(
            status_code=400,
            detail="Only assistant messages can be imported."
        )

    # Read the structured AI response
    try:
        assistant_data = json.loads(message["content"])

        if (
            assistant_data.get("response_type") != "study_plan"
            or assistant_data.get("plan") is None
        ):
            raise ValueError("This message does not contain a study plan.")

        # Validate the plan using our existing StudyPlan model
        validated_plan = StudyPlan.model_validate(
            assistant_data["plan"]
        )

    except (json.JSONDecodeError, ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid study plan: {error}"
        )

    # Import the plan into the database
    try:
        result = import_study_plan_from_chat_message(
            conversation_id,
            message_id,
            validated_plan.model_dump()
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "message": (
            "Study plan was already imported."
            if result["already_imported"]
            else "Study plan imported successfully."
        ),
        "plan_id": result["plan_id"],
        "already_imported": result["already_imported"]
    }