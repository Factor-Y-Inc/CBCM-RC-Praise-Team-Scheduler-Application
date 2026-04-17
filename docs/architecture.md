# Architecture & Design

## Overview

The Praise Team Scheduler is a desktop application for managing Sunday worship team assignments with quarter-based planning, Google Calendar integration, and DOCX export.

## Module Organization

### `src/scheduler_app/`

Main application package containing:

- **models/** — Pydantic data models
  - `entities.py` — Person, Role, Service, Availability, Assignment, Team
  
- **storage/** — Data persistence layer
  - `json_store.py` — JSON file-based relational storage with integrity checks
  
- **services/** — Business logic
  - `quarter.py` — Quarter date calculations and utilities
  - `roster.py` — Roster operations (assign, move, swap, validate)
  - `calendar_sync.py` — Google Calendar integration
  - `export.py` — DOCX export pipeline
  
- **ui/** — CustomTkinter GUI components
  - `app.py` — Main application window
  - `frames/` — Reusable UI frames (setup mode, maintenance mode, roster board)
  - `dialogs/` — Modal dialogs (move, swap, conflict resolution)
  
- **config.py** — Global paths and settings

### `config/`

Application configuration files:
- `.env` — Google API credentials (not committed)
- `.env.example` — Template for .env
- `schedule_template.docx` — DOCX template for exports

### `dataset/`

JSON relational datasets (auto-created):
- `people.json`
- `roles.json`
- `services.json`
- `availability.json`
- `assignments.json`
- `teams.json`
- `assignment_change_log.json`
- `calendar_sync_state.json`
- `settings.json`

### `tests/`

Unit and integration tests:
- `unit/` — Individual component tests
- `integration/` — End-to-end workflow tests
- `conftest.py` — Pytest fixtures and configuration

### `docs/`

Documentation:
- `architecture.md` — This file
- `dataset_schema.md` — Data model details
- `user_guide.md` — End-user guide

## Data Flow

```
1. User enters people/roles/teams in Setup Mode
   ↓
2. Data saved to JSON files with integrity checks
   ↓
3. Admin clicks "Sync Availability" from Google Calendar
   ↓
4. Calendar events parsed → availability.json updated
   ↓
5. Admin reviews conflicts and overrides
   ↓
6. Roster Board displays quarters with availability baseline
   ↓
7. Admin manually assigns, moves, swaps people (with warnings)
   ↓
8. Changes logged to assignment_change_log.json
   ↓
9. Export to DOCX with current assignments
```

## Key Design Patterns

1. **Relational JSON** — Normalized JSON files linked by stable IDs (no SQLite needed)
2. **Atomic Writes** — Write temp file → validate → replace original (prevents corruption)
3. **Immutable Audit Trail** — Every manual change logged with before/after state
4. **Quarter-Centric** — All data scoped to quarter_key for easy filtering
5. **Baseline + Overrides** — Google Calendar sync as baseline; manual edits persist unless explicitly reset
6. **Conflict Awareness** — Assignments can override unavailability with warnings

## Dependencies

See `requirements.txt` for full list. Key packages:
- **customtkinter** — GUI
- **pandas** — Data tables
- **python-docx** — DOCX generation
- **google-api-python-client** — Calendar API
- **pydantic** — Data validation
- **orjson** — Fast JSON
- **filelock** — Atomic writes
