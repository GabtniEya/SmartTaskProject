
from typing import List
import re
import unicodedata

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title="SmartTask AI - Service IA",
    version="2.0.0",
    description="Classification intelligente et recommandations de tâches."
)

# Mots-clés associés aux priorités
HIGH_KEYWORDS = {
    "urgent": 4,
    "urgente": 4,
    "urgemment": 4,
    "asap": 4,
    "immediatement": 4,
    "immediately": 4,
    "deadline": 3,
    "aujourd'hui": 3,
    "today": 3,
    "demain": 2,
    "tomorrow": 2,
    "examen": 3,
    "exam": 3,
    "rendu": 3,
    "livraison": 3,
    "bug": 2,
    "critique": 4,
    "critical": 4,
    "important": 2,
    "bloquant": 3,
    "production": 3,
    "reunion": 2,
    "meeting": 2
}

LOW_KEYWORDS = {
    "plus tard": 3,
    "un jour": 3,
    "optionnel": 3,
    "facultatif": 3,
    "idee": 2,
    "lecture": 1,
    "ranger": 2,
    "amelioration": 1,
    "later": 3,
    "someday": 3,
    "optional": 3,
    "whenever": 2
}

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


def normalize_text(value: str) -> str:
    """Remove accents and normalize text for keyword matching."""
    value = value.lower().strip()
    value = unicodedata.normalize("NFD", value)
    value = "".join(
        char for char in value
        if unicodedata.category(char) != "Mn"
    )
    return value


def calculate_priority(text: str):
    """Calculate a priority score from task keywords."""
    normalized = normalize_text(text)
    score = 0
    detected_high = []
    detected_low = []

    for keyword, weight in HIGH_KEYWORDS.items():
        if re.search(r"\b" + re.escape(keyword) + r"\b", normalized):
            score += weight
            detected_high.append(keyword)

    for keyword, weight in LOW_KEYWORDS.items():
        if keyword in normalized:
            score -= weight
            detected_low.append(keyword)

    if score >= 3:
        priority = "high"
    elif score <= -2:
        priority = "low"
    else:
        priority = "medium"

    return priority, score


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
    """Classify a task according to its title and description."""
    text = f"{task.title} {task.description}"
    priority, score = calculate_priority(text)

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

    # First recommendation
    first_task = todo[0]
    tips.append(
        f"Commencez par : \"{first_task.title}\" "
        f"(priorite : {first_task.priority})."
    )

    # Workload analysis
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

    # Priority distribution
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

    # Productivity advice
    tips.append(
        "Conseil : utilisez la methode Pomodoro "
        "(25 minutes de travail, 5 minutes de pause)."
    )

    return {"suggestions": tips}
