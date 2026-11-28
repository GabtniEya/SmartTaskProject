
from typing import List
from pathlib import Path
import joblib

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title="SmartTask AI - Service IA",
    version="3.0.0",
    description="Classification ML et recommandations de tâches."
)

# Load the trained ML model once
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "priority_model.joblib"
model = joblib.load(MODEL_PATH)

ORDER = {"high": 0, "medium": 1, "low": 2}


class TaskIn(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""


class TaskItem(BaseModel):
    title: str
    priority: str = "medium"
    status: str = "todo"


class SuggestIn(BaseModel):
    tasks: List[TaskItem]


@app.get("/")
def home():
    return {
        "service": "ai-service",
        "status": "success"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/classify")
def classify(task: TaskIn):
    """Classify a task using the trained ML model."""

    text = f"{task.title} {task.description}".strip()

    priority = model.predict([text])[0]
    probabilities = model.predict_proba([text])[0]
    score = round(float(max(probabilities)) * 100)

    return {
        "priority": priority,
        "score": score
    }


@app.post("/suggest")
def suggest(data: SuggestIn):
    """Generate recommendations based on unfinished tasks."""

    # Exclude completed tasks
    todo = [
        task for task in data.tasks
        if task.status.lower() != "done"
    ]

    if not todo:
        return {
            "suggestions": [
                "Felicitations ! Toutes les taches sont terminees. Prenez une pause !"
            ]
        }

    # Sort tasks by priority
    todo.sort(
        key=lambda task: ORDER.get(task.priority.lower(), 1)
    )

    high = [
        task for task in todo
        if task.priority.lower() == "high"
    ]

    medium = [
        task for task in todo
        if task.priority.lower() == "medium"
    ]

    low = [
        task for task in todo
        if task.priority.lower() == "low"
    ]

    tips = []

    first_task = todo[0]
    tips.append(
        f"Commencez par : \"{first_task.title}\" "
        f"(priorite : {first_task.priority})."
    )

    if len(high) >= 3:
        tips.append(
            f"Attention : vous avez {len(high)} taches urgentes. "
            "Traitez-les une par une et evitez le multitache."
        )
    elif len(high) == 1:
        tips.append(
            "Vous avez une tache urgente. "
            "Essayez de la terminer avant de passer aux autres."
        )

    if len(todo) >= 6:
        tips.append(
            f"Votre charge de travail est importante "
            f"({len(todo)} taches ouvertes). "
            "Divisez votre travail en petits objectifs."
        )

    if len(medium) > 0 and len(low) > len(medium) + len(high):
        tips.append(
            "Plusieurs taches sont de faible priorite. "
            "Gardez-les pour les moments moins charges."
        )

    if len(low) == len(todo):
        tips.append(
            "Aucune tache urgente detectee. "
            "Profitez-en pour avancer regulierement."
        )

    tips.append(
        "Conseil : utilisez la methode Pomodoro "
        "(25 minutes de travail, 5 minutes de pause)."
    )

    return {"suggestions": tips}
