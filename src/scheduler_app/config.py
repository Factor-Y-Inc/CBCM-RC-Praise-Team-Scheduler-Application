from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = BASE_DIR / "dataset"

DATASET_FILES = {
    "people": "people.json",
    "roles": "roles.json",
    "teams": "teams.json",
    "services": "services.json",
    "availability": "availability.json",
    "assignments": "assignments.json",
    "calendar_sync_state": "calendar_sync_state.json",
    "assignment_change_log": "assignment_change_log.json",
    "settings": "settings.json",
}

QUARTER_START_MONTH = 3
