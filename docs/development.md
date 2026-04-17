# Development Guide

## Setup

1. **Clone/create the project:**
   ```bash
   cd /path/to/CBCM-RC-Praise-Team-Scheduler-Application
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/Scripts/activate  # Windows
   # or
   source venv/bin/activate      # macOS/Linux
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Google Calendar API:**
   - Create a file `config/.env` with:
     ```
     GOOGLE_CALENDAR_ID=your-shared-calendar-id@group.calendar.google.com
     GOOGLE_CREDENTIALS_PATH=config/google_credentials.json
     ```
   - Get `google_credentials.json` from Google Cloud Console

5. **Run the app:**
   ```bash
   python main.py
   ```

## Project Structure

```
CBCM-RC-Praise-Team-Scheduler-Application/
├── src/
│   └── scheduler_app/
│       ├── __init__.py
│       ├── config.py
│       ├── models/
│       │   ├── __init__.py
│       │   └── entities.py
│       ├── storage/
│       │   ├── __init__.py
│       │   └── json_store.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── quarter.py
│       │   ├── roster.py
│       │   ├── calendar_sync.py
│       │   └── export.py
│       └── ui/
│           ├── __init__.py
│           ├── app.py
│           ├── frames/
│           │   ├── setup_mode.py
│           │   ├── maintenance_mode.py
│           │   └── roster_board.py
│           └── dialogs/
│               ├── move_dialog.py
│               ├── swap_dialog.py
│               └── sync_dialog.py
├── config/
│   ├── .env.example
│   └── schedule_template.docx
├── dataset/
│   ├── people.json
│   ├── roles.json
│   ├── services.json
│   ├── availability.json
│   ├── assignments.json
│   ├── teams.json
│   ├── assignment_change_log.json
│   ├── calendar_sync_state.json
│   └── settings.json
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_models.py
│   │   ├── test_json_store.py
│   │   ├── test_quarter_service.py
│   │   └── test_roster_service.py
│   └── integration/
│       ├── test_workflows.py
│       └── test_calendar_sync.py
├── docs/
│   ├── architecture.md
│   ├── development.md
│   ├── dataset_schema.md
│   └── user_guide.md
├── main.py
├── requirements.txt
├── pytest.ini
└── README.md
```

## Running Tests

Run all tests:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=src/scheduler_app --cov-report=html
```

Run specific test file:
```bash
pytest tests/unit/test_models.py -v
```

## Code Style

Use the included tools:

```bash
# Format code with black
black src/ tests/

# Check code quality with pylint
pylint src/scheduler_app

# Type checking with mypy
mypy src/scheduler_app
```

## Building Windows Executable

```bash
pyinstaller --onefile --windowed \
  --name "Praise Team Scheduler" \
  --icon assets/icon.ico \
  main.py
```

This creates a standalone .exe in the `dist/` folder.

## Common Development Tasks

### Add a new service
1. Create `src/scheduler_app/services/my_service.py`
2. Define service class with clear public methods
3. Add unit tests in `tests/unit/test_my_service.py`
4. Update `src/scheduler_app/services/__init__.py`

### Add a new UI frame
1. Create `src/scheduler_app/ui/frames/my_frame.py`
2. Inherit from `customtkinter.CTkFrame`
3. Add to `src/scheduler_app/ui/app.py`

### Add a new JSON dataset
1. Define schema in `src/scheduler_app/models/entities.py`
2. Add file mapping to `src/scheduler_app/config.py`
3. Add validation in `src/scheduler_app/storage/json_store.py`
4. Create seed data in `tests/conftest.py`

## Debugging

Enable debug mode in `src/scheduler_app/config.py`:
```python
DEBUG_MODE = True
```

This enables verbose logging and additional validation checks.

## Common Issues

**Google API auth fails:** Check that `.env` file exists and credentials are valid.

**JSON validation errors:** Run integrity checks with `JSONDataStore.validate_integrity()`.

**UI slow on large roster:** Consider pagination or caching in `RosterBoard`.

**Tests fail due to temp files:** Clean `tests/tmp/` directory or adjust `conftest.py` fixtures.
