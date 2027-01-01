// 1. Find the chatbot elements
const chatbotPage = document.querySelector(".chatbot-page");
const chatMessages = document.getElementById("chat-messages");
const chatInput = document.getElementById("chat-input");
const sendButton = document.getElementById("send-button");
const attachmentButton = document.getElementById("attachment-button");
const chatbotWelcome = document.getElementById("chatbot-welcome");
const conversationList = document.getElementById("conversation-list");

const newConversationButton = document.getElementById(
    "new-conversation-button"
);

let currentConversationId = null;

// Find the Study Plans page elements
const studyPlansList = document.getElementById("study-plans-list");
const studyPlansSection = document.getElementById("study-plans-section");

// Elements for displaying the selected study plan
const studyPlanDetails = document.getElementById("study-plan-details");
const selectedPlanHeader = document.getElementById("selected-plan-header");
const selectedPlanProgress = document.getElementById("selected-plan-progress");
const selectedPlanTasks = document.getElementById("selected-plan-tasks");

// Add Task form elements
const newTaskTitleInput = document.getElementById("new-task-title");
const newTaskDateInput = document.getElementById("new-task-date");
const newTaskHoursInput = document.getElementById("new-task-hours");
const addTaskButton = document.getElementById("add-task-button");


// Store all study plans
let studyPlans = [];

// Store the currently selected plan
let currentPlanId = null;

// Store the tasks belonging to the selected plan
let studyTasks = [];

// Find the navigation buttons
const aiNavButton = document.getElementById("ai-nav-button");
const plansNavButton = document.getElementById("plans-nav-button");
const calendarNavButton = document.getElementById("calendar-nav-button");

// Find the Calendar page section
const calendarSection = document.getElementById("calendar-section");
// Find the calendar navigation buttons
const previousMonthButton = document.getElementById("previous-month-button");
const nextMonthButton = document.getElementById("next-month-button");

// Find the calendar display elements
const calendarMonthYear = document.getElementById("calendar-month-year");
const calendarDays = document.getElementById("calendar-days");

// Find the selected date's task display elements
const selectedDateTitle = document.getElementById("selected-date-title");
const selectedDateTasks = document.getElementById("selected-date-tasks");

// Track the month and date currently shown in the calendar
const today = new Date();
let displayedCalendarMonth = new Date(today.getFullYear(), today.getMonth(), 1);
let selectedCalendarDate = new Date(
    today.getFullYear(),
    today.getMonth(),
    today.getDate()
);


// Switch between the three main pages
function showPage(page) {

    // Hide all pages first
    chatbotPage.hidden = true;
    studyPlansSection.hidden = true;
    calendarSection.hidden = true;

    // Remove active styling from all navigation buttons
    aiNavButton.classList.remove("active");
    plansNavButton.classList.remove("active");
    calendarNavButton.classList.remove("active");

    // Display the selected page
    if (page === "ai") {

        chatbotPage.hidden = false;
        aiNavButton.classList.add("active");

    } else if (page === "plans") {

        studyPlansSection.hidden = false;
        plansNavButton.classList.add("active");

    } else if (page === "calendar") {

        calendarSection.hidden = false;
        calendarNavButton.classList.add("active");

        displayCalendar();
    }
}

// Listen for navigation button clicks
aiNavButton.addEventListener("click", function() {
    showPage("ai");
});

plansNavButton.addEventListener("click", function() {
    showPage("plans");
});

// Switch to the Calendar page
calendarNavButton.addEventListener("click", function() {
    showPage("calendar");
});

previousMonthButton.addEventListener("click", function() {
    displayedCalendarMonth.setMonth(displayedCalendarMonth.getMonth() - 1);
    displayCalendar();
});

nextMonthButton.addEventListener("click", function() {
    displayedCalendarMonth.setMonth(displayedCalendarMonth.getMonth() + 1);
    displayCalendar();
});

// Add Task button event listener
addTaskButton.addEventListener("click", addNewTask);

// Send a message when the Send button is clicked
sendButton.addEventListener("click", sendMessage);

// Send a message when Enter is pressed
chatInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendMessage();
    }
});

newConversationButton.addEventListener(
    "click",
    startNewConversation
);

loadConversations();

function isSameDate(firstDate, secondDate) {
    return firstDate.getFullYear() === secondDate.getFullYear() &&
        firstDate.getMonth() === secondDate.getMonth() &&
        firstDate.getDate() === secondDate.getDate();
}

function getTasksForDate(date) {
    return studyPlans.flatMap(function(plan) {
        return plan.tasks
            .filter(function(task) {
                return isSameDate(new Date(task.date), date);
            })
            .map(function(task) {
                return { ...task, examName: plan.examName };
            });
    });
}

function displayCalendar() {
    const year = displayedCalendarMonth.getFullYear();
    const month = displayedCalendarMonth.getMonth();
    const firstWeekday = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();

    calendarMonthYear.textContent = displayedCalendarMonth.toLocaleDateString(
        "en-CA",
        { month: "long", year: "numeric" }
    );
    calendarDays.replaceChildren();

    for (let blankDay = 0; blankDay < firstWeekday; blankDay++) {
        const emptyCell = document.createElement("div");
        emptyCell.classList.add("calendar-empty-day");
        calendarDays.appendChild(emptyCell);
    }

    for (let day = 1; day <= daysInMonth; day++) {
        const date = new Date(year, month, day);
        const dateButton = document.createElement("button");
        dateButton.type = "button";
        dateButton.classList.add("calendar-day");
        dateButton.textContent = String(day);
        dateButton.setAttribute("aria-label", date.toLocaleDateString(
            "en-CA",
            { year: "numeric", month: "long", day: "numeric" }
        ));

        // Highlight today's date
        if (isSameDate(date, today)) {
            dateButton.classList.add("today");
        }
        // Highlight the date currently selected by the user
        if (isSameDate(date, selectedCalendarDate)) {
            dateButton.classList.add("selected");
        }
        
        if (getTasksForDate(date).length > 0) {
            dateButton.classList.add("has-tasks");
        }

        dateButton.addEventListener("click", function() {
            selectedCalendarDate = date;
            displayCalendar();
        });
        calendarDays.appendChild(dateButton);
    }

    displaySelectedDateTasks();
}

function displaySelectedDateTasks() {
    selectedDateTitle.textContent = selectedCalendarDate.toLocaleDateString(
        "en-CA",
        { weekday: "long", month: "long", day: "numeric", year: "numeric" }
    );
    selectedDateTasks.replaceChildren();

    const tasks = getTasksForDate(selectedCalendarDate);
    const exams = studyPlans.filter(function(plan) {
        return plan.examDate === [
            selectedCalendarDate.getFullYear(),
            String(selectedCalendarDate.getMonth() + 1).padStart(2, "0"),
            String(selectedCalendarDate.getDate()).padStart(2, "0")
        ].join("-");
    });

    if (tasks.length === 0 && exams.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.textContent = "No study tasks or exams scheduled.";
        selectedDateTasks.appendChild(emptyMessage);
        return;
    }

    exams.forEach(function(plan) {
        const exam = document.createElement("p");
        exam.textContent = plan.examName + " exam";
        selectedDateTasks.appendChild(exam);
    });

    tasks.forEach(function(task) {
        const taskItem = document.createElement("p");
        taskItem.textContent =
            task.examName + ": " + task.title + " (" + task.hours + " hours)";
        selectedDateTasks.appendChild(taskItem);
    });
}

// Display the details of a selected study plan
function displaySelectedPlan(plan) {

    // Show the selected plan's details
    studyPlanDetails.hidden = false;

    // Clear the previous plan information
    selectedPlanHeader.replaceChildren();

    // Display the exam name
    const planTitle = document.createElement("h2");
    planTitle.textContent = plan.examName;

    // Display the exam date
    const examDate = document.createElement("p");
    examDate.textContent = "Exam date: " + plan.examDate;

    // Display available study hours
    const dailyHours = document.createElement("p");
    dailyHours.textContent =
        "Available study time: " + plan.studyHours + " hours per day";

    selectedPlanHeader.appendChild(planTitle);
    selectedPlanHeader.appendChild(examDate);
    selectedPlanHeader.appendChild(dailyHours);

    const renamePlanButton = document.createElement("button");
    renamePlanButton.type = "button";
    renamePlanButton.textContent = "Rename plan";
    renamePlanButton.classList.add("plan-action-button");
    renamePlanButton.addEventListener("click", function() {
        const newName = prompt("Enter the new exam name:", plan.examName);

        if (newName === null) {
            return;
        }

        if (newName.trim() === "") {
            alert("Exam name cannot be empty.");
            return;
        }

        savePlanName(plan, newName.trim());
    });
    selectedPlanHeader.appendChild(renamePlanButton);

    // Calculate study progress
    const completedTasks = plan.tasks.filter(function(task) {
        return task.completed;
    }).length;

    const totalTasks = plan.tasks.length;

    const percentage = totalTasks === 0
        ? 0
        : Math.round(completedTasks / totalTasks * 100);

    // Display progress
    selectedPlanProgress.textContent =
        "Study progress: " + percentage + "% (" +
        completedTasks + "/" + totalTasks + " tasks completed)";

    // Clear the previous task list
    selectedPlanTasks.replaceChildren();

    // Display each task
    plan.tasks.forEach(function(task) {

        const taskItem = document.createElement("div");
        taskItem.classList.add("study-task-item");

        // Display the task date
        const taskDate = document.createElement("h3");
        taskDate.textContent = task.date.toLocaleDateString(
            "en-CA",
            {
                weekday: "long",
                month: "long",
                day: "numeric"
            }
        );

        // Create a checkbox
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = task.completed;

        // Display the task title and hours
        const taskDescription = document.createElement("label");
        taskDescription.textContent =
            task.title + " (" + task.hours + " hours)";

        // Connect the checkbox to its task description
        taskDescription.prepend(checkbox);

        // Create one form for editing all task details
        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.type = "button";
        editButton.classList.add("task-action-button");

        const scheduleForm = document.createElement("form");
        scheduleForm.classList.add("task-edit-form");
        scheduleForm.hidden = true;

        const titleLabel = document.createElement("label");
        titleLabel.textContent = "Task title";
        const titleInput = document.createElement("input");
        titleInput.type = "text";
        titleInput.required = true;
        titleInput.maxLength = 200;
        titleInput.value = task.title;
        titleLabel.appendChild(titleInput);

        const dateLabel = document.createElement("label");
        dateLabel.textContent = "Study date";
        const dateInput = document.createElement("input");
        dateInput.type = "date";
        dateInput.required = true;
        dateInput.value = [
            task.date.getFullYear(),
            String(task.date.getMonth() + 1).padStart(2, "0"),
            String(task.date.getDate()).padStart(2, "0")
        ].join("-");
        dateLabel.appendChild(dateInput);

        const hoursLabel = document.createElement("label");
        hoursLabel.textContent = "Study hours (1-24)";
        const hoursInput = document.createElement("input");
        hoursInput.type = "number";
        hoursInput.min = "1";
        hoursInput.max = "24";
        hoursInput.step = "1";
        hoursInput.required = true;
        hoursInput.value = String(task.hours);
        hoursLabel.appendChild(hoursInput);

        const saveScheduleButton = document.createElement("button");
        saveScheduleButton.type = "submit";
        saveScheduleButton.textContent = "Save changes";
        saveScheduleButton.classList.add("task-action-button");

        const cancelScheduleButton = document.createElement("button");
        cancelScheduleButton.type = "button";
        cancelScheduleButton.textContent = "Cancel";
        cancelScheduleButton.classList.add("task-action-button");
        cancelScheduleButton.addEventListener("click", function() {
            scheduleForm.hidden = true;
        });

        scheduleForm.appendChild(titleLabel);
        scheduleForm.appendChild(dateLabel);
        scheduleForm.appendChild(hoursLabel);
        scheduleForm.appendChild(saveScheduleButton);
        scheduleForm.appendChild(cancelScheduleButton);

        editButton.addEventListener("click", function() {
            scheduleForm.hidden = !scheduleForm.hidden;
        });

        scheduleForm.addEventListener("submit", function(event) {
            event.preventDefault();
            saveTaskDetails(
                task,
                plan,
                titleInput.value,
                dateInput.value,
                Number(hoursInput.value)
            );
        });


        // Create a Delete button
        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.type = "button";
        deleteButton.classList.add("task-action-button");

        // Delete the task when clicked
        deleteButton.addEventListener("click", function() {

            const confirmed = confirm(
                "Are you sure you want to delete this task?"
            );

            if (!confirmed) {
                return;
            }

            deleteTask(task, plan);

        });


        // Save changes when the checkbox is clicked
        checkbox.addEventListener("change", async function() {
            try {
                const response = await fetch(
                    `/api/tasks/${task.id}`,
                    {
                        method: "PUT",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            completed: checkbox.checked
                        })
                    }
                );

                if (!response.ok) {
                    throw new Error("Could not update task.");
                }

                // Update the task in our local data
                task.completed = checkbox.checked;

                // Refresh the selected plan and its progress
                displaySelectedPlan(plan);
                displayStudyPlans();

            } catch (error) {
                console.error("Error updating task:", error);

                // Restore the previous checkbox state
                checkbox.checked = task.completed;

                alert("Unable to save your task completion. Please try again.");
            }
        });

        taskItem.appendChild(taskDate);
        taskItem.appendChild(taskDescription);
        taskItem.appendChild(editButton);
        taskItem.appendChild(deleteButton);
        taskItem.appendChild(scheduleForm);

        selectedPlanTasks.appendChild(taskItem);

    });

}

async function saveTaskDetails(task, plan, title, date, hours) {
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
        alert("Task title cannot be empty.");
        return;
    }

    if (!date) {
        alert("Please select a study date.");
        return;
    }

    if (!Number.isInteger(hours) || hours < 1 || hours > 24) {
        alert("Study hours must be between 1 and 24.");
        return;
    }

    try {
        const response = await fetch(`/api/tasks/${task.id}/details`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                title: trimmedTitle,
                date: date,
                hours: hours
            })
        });

        if (!response.ok) {
            throw new Error("Could not update task details.");
        }

        task.title = trimmedTitle;
        task.date = parseLocalDate(date);
        task.hours = hours;
        displaySelectedPlan(plan);
        displayStudyPlans();
    } catch (error) {
        console.error("Error updating task details:", error);
        alert("Unable to update the task. Please try again.");
    }
}

async function savePlanName(plan, newName) {
    try {
        const response = await fetch(`/api/study-plans/${plan.id}`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ exam_name: newName })
        });

        if (!response.ok) {
            throw new Error("Could not rename study plan.");
        }

        plan.examName = newName;
        displaySelectedPlan(plan);
        displayStudyPlans();
    } catch (error) {
        console.error("Error renaming study plan:", error);
        alert("Unable to rename the study plan. Please try again.");
    }
}


async function addNewTask() {

    // Make sure a study plan is selected
    if (currentPlanId === null) {
        alert("Please select a study plan first.");
        return;
    }

    // Get the values entered by the user
    const title = newTaskTitleInput.value.trim();
    const date = newTaskDateInput.value;
    const hours = Number(newTaskHoursInput.value);

    // Validate the task title
    if (title === "") {
        alert("Please enter a task title.");
        return;
    }

    // Validate the date
    if (date === "") {
        alert("Please select a study date.");
        return;
    }

    // Validate study hours
    if (!Number.isInteger(hours) || hours < 1 || hours > 24) {
        alert("Study hours must be between 1 and 24.");
        return;
    }

    try {

        // Send the new task to the backend
        const response = await fetch(
            `/api/study-plans/${currentPlanId}/tasks`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    title: title,
                    date: date,
                    hours: hours
                })
            }
        );

        if (!response.ok) {
            throw new Error("Could not add the task.");
        }

        // Find the selected study plan
        const selectedPlan = studyPlans.find(function(plan) {
            return plan.id === currentPlanId;
        });

        // Create the new task in our local data
        const newTask = {
            id: (await response.json()).task_id,
            title: title,
            date: new Date(date + "T00:00:00"),
            completed: false,
            hours: hours
        };

        // Add the task to the selected plan
        selectedPlan.tasks.push(newTask);

        // Refresh the displayed plan
        displaySelectedPlan(selectedPlan);
        displayStudyPlans();

        // Clear the input fields
        newTaskTitleInput.value = "";
        newTaskDateInput.value = "";
        newTaskHoursInput.value = "1";

    } catch (error) {

        console.error("Error adding task:", error);

        alert("Unable to add the task. Please try again.");

    }

}


async function deleteTask(task, plan) {

    try {

        // Send a DELETE request to the backend
        const response = await fetch(
            `/api/tasks/${task.id}`,
            {
                method: "DELETE"
            }
        );

        // Check whether the request succeeded
        if (!response.ok) {
            throw new Error("Could not delete task.");
        }

        // Remove the task from the local study plan
        plan.tasks = plan.tasks.filter(function(existingTask) {
            return existingTask.id !== task.id;
        });

        // Refresh the selected plan
        displaySelectedPlan(plan);
        displayStudyPlans();

    } catch (error) {

        console.error("Error deleting task:", error);

        alert("Unable to delete the task. Please try again.");

    }

}


function displayStudyPlans() {

    // Clear the list before displaying plans
    studyPlansList.replaceChildren();

    // Check whether any study plans exist
    if (studyPlans.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.textContent = "You haven't created any study plans yet.";

        studyPlansList.appendChild(emptyMessage);
        return;
    }

    // Display each study plan
    studyPlans.forEach(function(plan) {

        // Create a container for this study plan
        const planCard = document.createElement("div");
        planCard.classList.add("study-plan-card");

        // Calculate study progress
        const completedTasks = plan.tasks.filter(function(task) {
            return task.completed;
        }).length;

        const totalTasks = plan.tasks.length;

        const progress = totalTasks === 0
            ? 0
            : Math.round((completedTasks / totalTasks) * 100);

        // Display the exam name
        const planTitle = document.createElement("h3");
        planTitle.textContent = plan.examName;

        // Display the exam date
        const planDate = document.createElement("p");
        planDate.textContent = "Exam date: " + plan.examDate;

        // Display study progress
        const planProgress = document.createElement("p");
        planProgress.textContent =
            "Progress: " + progress + "% (" +
            completedTasks + "/" + totalTasks + " tasks completed)";
        
        // Create a delete button
        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.classList.add("delete-plan-button");

        // Add information to the card
        planCard.appendChild(planTitle);
        planCard.appendChild(planDate);
        planCard.appendChild(planProgress);

        // Delete the study plan when the button is clicked
        deleteButton.addEventListener("click", async function(event) {
            event.stopPropagation();

            try {
                // Send a DELETE request to FastAPI
                const response = await fetch(`/api/study-plans/${plan.id}`, {
                    method: "DELETE"
                });

                if (!response.ok) {
                    throw new Error("Failed to delete study plan.");
                }

                // Remove the plan from our frontend array
                studyPlans = studyPlans.filter(function(savedPlan) {
                    return savedPlan.id !== plan.id;
                });

                // If the deleted plan was selected, clear the current display
                if (currentPlanId === plan.id) {
                    currentPlanId = null;
                    studyTasks = [];
                    studyPlanDetails.hidden = true;
                }

                // Refresh the Study Plans page
                displayStudyPlans();

                console.log("Study plan deleted successfully!");

            } catch (error) {
                console.error("Error deleting study plan:", error);
                alert("Unable to delete study plan. Please try again.");
            }
        });

        planCard.appendChild(deleteButton);

        // Select this study plan when its card is clicked
        planCard.addEventListener("click", function() {

            // Remember the selected plan
            currentPlanId = plan.id;

            // Store its tasks
            studyTasks = plan.tasks;

            // Display its details
            displaySelectedPlan(plan);

        });

        // Add the card to the page
        studyPlansList.appendChild(planCard);
    });
}


// Convert a date string into a local JavaScript Date object
function parseLocalDate(dateString) {
    const [year, month, day] = dateString.split("-").map(Number);

    return new Date(year, month - 1, day);
}


// Convert a study plan from the backend format
// into the format our frontend uses
function convertStudyPlan(plan) {

    return {
        id: plan.id,
        examName: plan.exam_name,
        examDate: plan.exam_date,
        studyHours: plan.study_hours,

        tasks: plan.tasks.map(function(task) {
            return {
                id: task.id,
                title: task.title,
                date: parseLocalDate(task.date),
                completed: Boolean(task.completed),
                hours: task.hours
            };
        })
    };
}

// Retrieve study plans from the FastAPI backend
async function loadStudyPlans() {

    try {
        const response = await fetch("/api/study-plans");

        if (!response.ok) {
            throw new Error("Failed to load study plans.");
        }

        const data = await response.json();

        // Convert backend data into our frontend format
        studyPlans = data.map(convertStudyPlan);

        // Display all saved study plans
        displayStudyPlans();

        // Display all saved study plans
        displayStudyPlans();

        // Refresh the calendar using the latest saved plans
        displayCalendar();

    } catch (error) {
        console.error("Error loading study plans:", error);
        alert("Unable to load your study plans. Please try again.");
    }
}

// Load study plans from the backend when the page opens
loadStudyPlans();

async function sendMessage() {

    const message = chatInput.value.trim();

    if (message === "") return;

    chatInput.value = "";

    chatbotWelcome.hidden = true;

    // Create a conversation if one hasn't been selected
    if (currentConversationId === null) {

        try {
            const createResponse = await fetch("/api/conversations", {
                method: "POST"
            });

            if (!createResponse.ok) {
                throw new Error("Could not create conversation.");
            }

            const newConversation = await createResponse.json();

            currentConversationId = newConversation.id;

        } catch (error) {
            console.error(error);
            addChatMessage(
                "Sorry, I couldn't start a new conversation.",
                "assistant"
            );
            return;
        }
    }

    // Display the user's message
    addChatMessage(message, "user");

    try {

        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                conversation_id: currentConversationId,
                message: message
            })
        });

        if (!response.ok) {
            throw new Error("Could not get an AI response.");
        }

        const data = await response.json();

        // Display Examly's response and any generated study plan
        displayAssistantResponse(
            data,
            currentConversationId,
            data.message_id
        );

        // Refresh the conversation sidebar
        await loadConversations();

    } catch (error) {

        console.error("Chatbot error:", error);

        addChatMessage(
            "Sorry, something went wrong. Please try again.",
            "assistant"
        );
    }
}

async function startNewConversation() {

    try {

        const response = await fetch("/api/conversations", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Could not create conversation.");
        }

        const data = await response.json();

        currentConversationId = data.id;

        // Clear the previous chat
        chatMessages.innerHTML = "";

        // Restore the welcome screen
        chatbotWelcome.hidden = false;

        // Show the initial greeting
        addChatMessage(
            "Hello! What exam are you preparing for? You can tell me about your courses, study materials, or anything you'd like help reviewing.",
            "assistant"
        );

        // Clear the input
        chatInput.value = "";

        await loadConversations();

    } catch (error) {

        console.error("New conversation error:", error);

        alert("Could not create a new conversation.");

    }
}

async function loadConversations() {

    try {

        const response = await fetch("/api/conversations");

        if (!response.ok) {
            throw new Error("Could not load conversations.");
        }

        const data = await response.json();

        conversationList.innerHTML = "";

        data.conversations.forEach(conversation => {

            const conversationDiv = document.createElement("div");
            conversationDiv.classList.add("conversation-item");

            // Button to open the conversation
            const openButton = document.createElement("button");

            openButton.textContent = conversation.title;
            openButton.classList.add("conversation-title");

            openButton.addEventListener("click", () => {
                openConversation(conversation.id);
            });

            // Button to delete the conversation
            const deleteButton = document.createElement("button");

            deleteButton.textContent = "×";
            deleteButton.classList.add("delete-conversation-button");
            deleteButton.title = "Delete conversation";

            deleteButton.addEventListener("click", (event) => {
                event.stopPropagation();
                deleteConversation(conversation.id);
            });

            conversationDiv.appendChild(openButton);
            conversationDiv.appendChild(deleteButton);

            conversationList.appendChild(conversationDiv);

        });

    } catch (error) {

        console.error("Loading conversations error:", error);

    }
}

async function openConversation(conversationId) {

    try {

        const response = await fetch(
            `/api/conversations/${conversationId}`
        );

        if (!response.ok) {
            throw new Error("Could not open conversation.");
        }

        const data = await response.json();

        currentConversationId = data.id;

        // Clear the current messages
        chatMessages.innerHTML = "";

        // Hide the welcome section
        chatbotWelcome.hidden = true;

        // Display all previously saved messages
        data.messages.forEach(function(message) {

            // User messages are still displayed as ordinary text
            if (message.role === "user") {
                addChatMessage(message.content, "user");
                return;
            }

            // Try to interpret saved assistant messages as structured JSON
            try {
                const assistantData = JSON.parse(message.content);

                if (
                    assistantData.response_type &&
                    assistantData.reply
                ) {
                    displayAssistantResponse(
                        assistantData,
                        conversationId,
                        message.id,
                        message.imported_plan_id
                    );
                } else {
                    addChatMessage(message.content, "assistant");
                }

            } catch (error) {
                // Older assistant messages may be ordinary text
                addChatMessage(message.content, "assistant");
            }

        });

    } catch (error) {

        console.error("Opening conversation error:", error);

        alert("Could not open this conversation.");

    }
}

async function deleteConversation(conversationId) {

    const confirmed = confirm(
        "Are you sure you want to delete this conversation?"
    );

    if (!confirmed) return;

    try {

        const response = await fetch(
            `/api/conversations/${conversationId}`,
            {
                method: "DELETE"
            }
        );

        if (!response.ok) {
            throw new Error("Could not delete conversation.");
        }

        // If the currently open conversation was deleted
        if (currentConversationId === conversationId) {

            currentConversationId = null;

            chatMessages.innerHTML = "";

            chatbotWelcome.hidden = false;

            addChatMessage(
                "Hello! What exam are you preparing for? You can tell me about your courses, study materials, or anything you'd like help reviewing.",
                "assistant"
            );
        }

        await loadConversations();

    } catch (error) {

        console.error("Deleting conversation error:", error);

        alert("Could not delete conversation.");

    }
}

function addChatMessage(message, sender) {

    // Create the main message container
    const messageDiv = document.createElement("div");

    // Assign the appropriate CSS class
    messageDiv.classList.add("chat-message");

    if (sender === "user") {
        messageDiv.classList.add("user-message");
    } else {
        messageDiv.classList.add("assistant-message");
    }

    // Create the message content container
    const contentDiv = document.createElement("div");

    contentDiv.classList.add("message-content");

    // Insert the message as text
    contentDiv.textContent = message;

    // Add the content to the message container
    messageDiv.appendChild(contentDiv);

    // Add the message to the conversation
    chatMessages.appendChild(messageDiv);

    // Scroll to the newest message
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function displayAssistantResponse(
    assistantData,
    conversationId,
    messageId,
    importedPlanId = null
) {
    // Display the assistant's written reply first
    addChatMessage(assistantData.reply, "assistant");

    // If the AI did not generate a study plan, stop here
    if (
        assistantData.response_type !== "study_plan" ||
        !assistantData.plan
    ) {
        return;
    }

    const plan = assistantData.plan;

    // Create a container for the proposed study plan
    const planCard = document.createElement("div");
    planCard.classList.add("chat-message", "assistant-message");

    const cardContent = document.createElement("div");
    cardContent.classList.add("message-content");

    const planTitle = document.createElement("h3");
    planTitle.textContent = plan.exam_name;

    const examDate = document.createElement("p");
    examDate.textContent = "Exam date: " + plan.exam_date;

    const studyHours = document.createElement("p");
    studyHours.textContent =
        "Available study time: " + plan.study_hours + " hours per day";

    const taskHeading = document.createElement("h4");
    taskHeading.textContent = "Your proposed study tasks";

    const taskList = document.createElement("ul");

    plan.tasks.forEach(function(task) {
        const taskItem = document.createElement("li");

        taskItem.textContent =
            task.date + ": " + task.title +
            " (" + task.hours + " hours)";

        taskList.appendChild(taskItem);
    });

    const importStatus = document.createElement("p");

    const importButton = document.createElement("button");
    importButton.type = "button";
    importButton.classList.add("import-plan-button");

    // Check whether this plan has already been imported
    if (importedPlanId !== null && importedPlanId !== undefined) {
        importButton.textContent = "Already imported";
        importButton.disabled = true;
        importStatus.textContent =
            "This study plan is already saved in Study Plans.";
    } else {
        importButton.textContent = "Import to Study Plans";

        importButton.addEventListener("click", async function() {
            importButton.disabled = true;
            importButton.textContent = "Importing...";

            try {
                const response = await fetch(
                    `/api/conversations/${conversationId}/messages/${messageId}/import`,
                    {
                        method: "POST"
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.detail || "Could not import the study plan."
                    );
                }

                importButton.textContent = "Already imported";
                importStatus.textContent =
                    "Your study plan has been saved successfully!";

                // Refresh the saved study plans and calendar
                await loadStudyPlans();

            } catch (error) {
                console.error("Importing study plan error:", error);

                importButton.disabled = false;
                importButton.textContent = "Import to Study Plans";

                importStatus.textContent =
                    "Unable to import the plan. Please try again.";

                alert(error.message);
            }
        });

        // A message ID is required by the import endpoint
        if (!messageId) {
            importButton.disabled = true;
            importStatus.textContent =
                "This plan cannot be imported because its message ID is missing.";
        }
    }

    cardContent.appendChild(planTitle);
    cardContent.appendChild(examDate);
    cardContent.appendChild(studyHours);
    cardContent.appendChild(taskHeading);
    cardContent.appendChild(taskList);
    cardContent.appendChild(importButton);
    cardContent.appendChild(importStatus);

    planCard.appendChild(cardContent);
    chatMessages.appendChild(planCard);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}
