"""File-based workspace for communication between generator and evaluator agents.

Workspace layout:
    workspace/
    ├── config.json              # Harness config (prompt, thresholds, models)
    ├── progress.json            # Current harness state
    ├── app/                     # Generated website files (latest iteration)
    │   ├── index.html
    │   ├── style.css
    │   └── script.js
    ├── feedback/
    │   ├── iteration-1.json     # Evaluator feedback for iteration 1
    │   ├── iteration-2.json     # ...
    │   └── ...
    └── screenshots/
        ├── iteration-1.png
        └── ...
"""

import json
import os
import shutil

from harness.models import EvaluationResult, HarnessConfig, HarnessProgress


def init_workspace(work_dir: str) -> None:
    """Create workspace directory structure, cleaning stale artifacts."""
    for subdir in ["app", "feedback", "screenshots"]:
        path = os.path.join(work_dir, subdir)
        if os.path.exists(path):
            shutil.rmtree(path)
        os.makedirs(path)

    # Clean stale top-level artifacts
    for filename in ["progress.json", "config.json"]:
        path = os.path.join(work_dir, filename)
        if os.path.exists(path):
            os.remove(path)


# --- Config ---


def write_config(work_dir: str, config: HarnessConfig) -> None:
    path = os.path.join(work_dir, "config.json")
    with open(path, "w") as f:
        json.dump(config.model_dump(), f, indent=2)


def read_config(work_dir: str) -> HarnessConfig:
    path = os.path.join(work_dir, "config.json")
    with open(path) as f:
        return HarnessConfig(**json.load(f))


# --- Progress ---


def write_progress(work_dir: str, progress: HarnessProgress) -> None:
    path = os.path.join(work_dir, "progress.json")
    with open(path, "w") as f:
        json.dump(progress.model_dump(), f, indent=2)


def read_progress(work_dir: str) -> HarnessProgress:
    path = os.path.join(work_dir, "progress.json")
    with open(path) as f:
        return HarnessProgress(**json.load(f))


# --- Feedback ---


def write_feedback(work_dir: str, iteration: int, result: EvaluationResult) -> None:
    path = os.path.join(work_dir, "feedback", f"iteration-{iteration}.json")
    with open(path, "w") as f:
        json.dump(result.model_dump(), f, indent=2)


def read_feedback(work_dir: str, iteration: int) -> EvaluationResult:
    path = os.path.join(work_dir, "feedback", f"iteration-{iteration}.json")
    with open(path) as f:
        return EvaluationResult(**json.load(f))


def get_latest_feedback_path(work_dir: str, iteration: int) -> str | None:
    """Return the path to the latest feedback file, or None if no feedback yet."""
    path = os.path.join(work_dir, "feedback", f"iteration-{iteration}.json")
    return path if os.path.exists(path) else None


# --- App files ---


def get_app_dir(work_dir: str) -> str:
    return os.path.join(work_dir, "app")


def read_app_files(work_dir: str) -> dict[str, str]:
    """Read all HTML/CSS/JS files from the app directory."""
    app_dir = get_app_dir(work_dir)
    files: dict[str, str] = {}
    for filename in os.listdir(app_dir):
        if filename.endswith((".html", ".css", ".js")):
            with open(os.path.join(app_dir, filename)) as f:
                files[filename] = f.read()
    return files


# --- Screenshots ---


def get_screenshot_path(work_dir: str, iteration: int) -> str:
    return os.path.join(work_dir, "screenshots", f"iteration-{iteration}.png")
