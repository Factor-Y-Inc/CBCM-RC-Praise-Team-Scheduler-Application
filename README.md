# CBCM RC Praise Team Scheduler Application

Desktop scheduler for quarter-based Sunday worship team planning with:

- JSON multi-file relational dataset under `dataset/`
- Quarter planning (custom quarter cycle start month: March)
- Google Calendar sync as baseline availability
- Manual move/swap overrides that persist after re-sync
- DOCX schedule export (implementation scaffolded)

## Quick Start

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python main.py
```

## Current Implementation Scope

- Data models and JSON repository with integrity checks
- Quarter utilities and quarter generation service
- Roster move/swap service with warnings and hard-block rules
- GUI starter screen for quarter roster actions
- Dataset bootstrap files in `dataset/`
