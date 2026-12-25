// 1. Find the form elements
const examNameInput = document.getElementById("exam-name");
const examDateInput = document.getElementById("exam-date");
const studyHoursInput = document.getElementById("study-hours");
const studyTopicsInput = document.getElementById("study-topics");
const generateButton = document.getElementById("generate-button");
const studyPlansList = document.getElementById("study-plans-list");

// Store all study plans
let studyPlans = [];

// Store the ID of the currently selected plan
let currentPlanId = null;

// Store the tasks belonging to the currently selected plan
let studyTasks = [];

// 2. Find the elements where we will display the study plan
const resultSection = document.getElementById("result-section");
const planDescription = document.getElementById("plan-description");
const studyPlanContainer = document.getElementById("study-plan");

// Find the navigation buttons
const aiNavButton = document.getElementById("ai-nav-button");
const plansNavButton = document.getElementById("plans-nav-button");
const calendarNavButton = document.getElementById("calendar-nav-button");

// Find the main page sections
const welcomeSection = document.querySelector(".welcome-section");
const plannerCard = document.querySelector(".planner-card");
const studyPlansSection = document.getElementById("study-plans-section");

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

// Switch between the AI Assistant and Study Plans pages
function showPage(page) {

    // Hide all page sections first
    welcomeSection.hidden = true;
    plannerCard.hidden = true;
    resultSection.hidden = true;
    studyPlansSection.hidden = true;
    calendarSection.hidden = true;

    // Remove the active style from all navigation buttons
    aiNavButton.classList.remove("active");
    plansNavButton.classList.remove("active");
    calendarNavButton.classList.remove("active");

    // Show the selected page
    if (page === "ai") {
        welcomeSection.hidden = false;
        plannerCard.hidden = false;

        // Only show the result if a plan is currently selected
        resultSection.hidden = studyTasks.length === 0;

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

// 3. Listen for the Generate button click
generateButton.addEventListener("click", async function() {

    // Get the user's information
    const examName = examNameInput.value.trim();
    const examDate = examDateInput.value;
    const studyHours = Number(studyHoursInput.value);
    

    // Separate topics using commas, semicolons, or new lines
    const topics = studyTopicsInput.value
        .split(/[,;\n]/)
        .map(topic => topic.trim())
        .filter(topic => topic !== "");

    // Check that all information is valid
    if (!examName || !examDate || !studyHours || topics.length === 0) {
        alert("Please fill in all the fields!");
        return;
    }

    if (studyHours < 1 || studyHours > 24) {
        alert("Please enter between 1 and 24 study hours.");
        return;
    }

    // Convert the exam date into a JavaScript Date object
    const [year, month, day] = examDate.split("-").map(Number);
    const examDay = new Date(year, month - 1, day);

    // Get today's date, with the time set to midnight
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    // Calculate the number of days available for studying
    const millisecondsPerDay = 1000 * 60 * 60 * 24;

    const daysAvailable = Math.round(
        (examDay - today) / millisecondsPerDay
    );

    if (daysAvailable <= 0) {
        alert("Please choose an exam date in the future.");
        return;
    }

    // 4. Clear any previously generated study plan
    studyPlanContainer.replaceChildren();

    // Display the plan description
    planDescription.textContent =
        examName + " | " + studyHours + " hours per day";

    // 5. Distribute topics across the available days

    studyTasks = [];

    for (let i = 0; i < daysAvailable; i++) {

        const startIndex = Math.floor(
            i * topics.length / daysAvailable
        );

        const endIndex = Math.floor(
            (i + 1) * topics.length / daysAvailable
        );

        const dailyTopics = topics.slice(startIndex, endIndex);

        const taskText = dailyTopics.length > 0
            ? dailyTopics.join(", ")
            : "Review previous topics";

        // Calculate the study date
        const studyDate = new Date(today);
        studyDate.setDate(today.getDate() + i + 1);

        // Create a task object
        const task = {
            title: taskText,
            date: studyDate,
            completed: false,
            hours: studyHours
        };

        // Add the task to our array
        studyTasks.push(task);
    }
    console.log("Tasks created:", studyTasks);
    console.log("Number of tasks:", studyTasks.length);

    // Prepare the study plan data for the backend
    const requestData = {
        exam_name: examName,
        exam_date: examDate,
        study_hours: studyHours,

        tasks: studyTasks.map(function(task) {
            return {
                title: task.title,

                date: [
                    task.date.getFullYear(),
                    String(task.date.getMonth() + 1).padStart(2, "0"),
                    String(task.date.getDate()).padStart(2, "0")
                ].join("-"),

                completed: task.completed,
                hours: task.hours
            };
        })
    };

    try {
        // Send the new study plan to FastAPI
        const response = await fetch("/api/study-plans", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(requestData)
        });

        if (!response.ok) {
            throw new Error("Failed to save study plan.");
        }

        // Reload study plans, including their database IDs
        await loadStudyPlans();

        console.log("Study plan saved successfully!");

    } catch (error) {
        console.error("Error saving study plan:", error);
        alert("Unable to save your study plan. Please try again.");
    }
});


function displayStudyPlan() {

    // Clear the previous schedule
    studyPlanContainer.replaceChildren();

    // Display each task
    studyTasks.forEach(function(task, index) {

        // Create a card
        const dayCard = document.createElement("div");
        dayCard.classList.add("study-day");

        // Create the date heading
        const dayHeading = document.createElement("h3");

        dayHeading.textContent = task.date.toLocaleDateString(
            "en-CA",
            {
                weekday: "long",
                month: "long",
                day: "numeric"
            }
        );

        // Create the checkbox
        const checkboxContainer = document.createElement("div");
        checkboxContainer.classList.add("task-checkbox");

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.id = "task-" + index;
        checkbox.checked = task.completed;

        // Create the task label
        const label = document.createElement("label");
        label.htmlFor = checkbox.id;

        label.textContent =
            task.title + " (" + task.hours + " hours)";

        
    checkbox.addEventListener("change", async function() {
        const newCompletedStatus = checkbox.checked;

        try {
            // Send the updated completion status to FastAPI
            const response = await fetch(`/api/tasks/${task.id}`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    completed: newCompletedStatus
                })
            });

            if (!response.ok) {
                throw new Error("Failed to update task.");
            }

            // Update the task in our frontend only after the backend succeeds
            task.completed = newCompletedStatus;

            updateProgress();

            console.log("Task completion updated successfully!");

        } catch (error) {
            console.error("Error updating task:", error);

            // Restore the checkbox if the database update failed
            checkbox.checked = !newCompletedStatus;

            alert("Unable to update task completion. Please try again.");
        }
    });

        // Assemble the card
        checkboxContainer.appendChild(checkbox);
        checkboxContainer.appendChild(label);

        dayCard.appendChild(dayHeading);
        dayCard.appendChild(checkboxContainer);

        studyPlanContainer.appendChild(dayCard);

    });

    // Update progress when the schedule is displayed
    updateProgress();

    // Show the study plan
    resultSection.hidden = false;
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
                    resultSection.hidden = true;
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

        // Select this study plan when the card is clicked
        planCard.addEventListener("click", function() {

            // Remember which plan the user selected
            currentPlanId = plan.id;

            // Load the selected plan's tasks
            studyTasks = plan.tasks;

            // Update the plan description
            planDescription.textContent =
                plan.examName + " | " +
                plan.studyHours + " hours per day";

            // Display the selected plan's tasks
            displayStudyPlan();

            // Switch to the AI Assistant page
            showPage("ai");
        });
        // Add the card to the page
        studyPlansList.appendChild(planCard);
    });
}


function updateProgress() {

    // Count the completed tasks
    const completedTasks = studyTasks.filter(
        task => task.completed
    ).length;

    // Calculate the percentage
    const totalTasks = studyTasks.length;

    const percentage = totalTasks === 0
        ? 0
        : Math.round(completedTasks / totalTasks * 100);

    // Update the text
    document.getElementById("progress-text").textContent =
        percentage + "%";

    // Update the progress bar
    document.getElementById("progress-fill").style.width =
        percentage + "%";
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

        // Select the most recently created study plan
        if (studyPlans.length > 0) {

            const currentPlan = studyPlans[studyPlans.length - 1];

            currentPlanId = currentPlan.id;
            studyTasks = currentPlan.tasks;

            planDescription.textContent =
                currentPlan.examName +
                " | " +
                currentPlan.studyHours +
                " hours per day";

            displayStudyPlan();

        } else {
            currentPlanId = null;
            studyTasks = [];
            resultSection.hidden = true;
        }

    } catch (error) {
        console.error("Error loading study plans:", error);
        alert("Unable to load your study plans. Please try again.");
    }
}

// Load study plans from the backend when the page opens
loadStudyPlans();
