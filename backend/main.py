
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

# Create our FastAPI application
app = FastAPI(
    title="Examly API",
    description="Backend for the Examly study planner",
    version="1.0.0"
)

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
