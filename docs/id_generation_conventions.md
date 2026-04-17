# ID Generation Conventions

## Overview

This document specifies the sequential ID generation system for all entities in the Praise Team Scheduler application. Sequential IDs (rather than UUIDs) are used for readability, debuggability, and human-friendly data management in spreadsheet/CSV exports.

## ID Format

All IDs follow the pattern: `{PREFIX}_{SEQUENCE}`

- **PREFIX**: 4-6 character lowercase identifier for the entity type
- **SEQUENCE**: Zero-padded 6-digit number (000001, 000002, etc.)

### Examples
- `person_000001` — First person
- `person_000042` — 42nd person
- `service_000001` — First service
- `team_000001` — First team

## Entity Types and ID Prefixes

### Core Entities

| Entity | Prefix | Example | Scope |
|--------|--------|---------|-------|
| Person | `person` | `person_000001` | Organization-wide |
| Role | `role` | `role_000001` | Organization-wide |
| Team | `team` | `team_000001` | Organization-wide |
| Service | `service` | `service_000001` | Quarter-wide |

### Assignment & Tracking Entities

| Entity | Prefix | Example | Scope |
|--------|--------|---------|-------|
| Assignment | `assign` | `assign_000001` | Quarter-wide |
| Availability | `avail` | `avail_000001` | Quarter-wide |
| AssignmentChange | `change` | `change_000001` | Organization-wide (audit trail) |

### Settings & Config

| Entity | Prefix | Example | Scope |
|--------|--------|---------|-------|
| Calendar Sync Event | `syncevent` | `syncevent_000001` | Organization-wide |

## Scope Definitions

**Organization-wide:** ID counter never resets; used for all entities across all time.
- Examples: `person_*`, `role_*`, `change_*`
- Use case: Audit trails, historical records, cross-quarter references

**Quarter-wide:** ID counter resets or isolates per quarter; used for time-bound data.
- Examples: `service_*`, `assign_*`, `avail_*`
- Use case: Quarter-specific scheduling, avoiding ID collision in per-quarter exports
- Stored as: `service_001` in quarter context, but globally may be `service_001`, `service_026`, `service_051` across Q1, Q2, Q3

## Sequence Tracking

Sequences are tracked in a dedicated `id_sequences.json` file in the `dataset/` directory:

```json
{
  "person": 42,
  "role": 8,
  "service": 152,
  "team": 5,
  "assign": 287,
  "avail": 287,
  "change": 156,
  "syncevent": 23
}
```

**Schema:**
- Key: Entity prefix (string)
- Value: Next available sequence number (integer)

**Semantics:**
- Value represents the **next** ID to assign, not the last assigned
- When assigning ID: use current value, then increment
- Example: If `"person": 42`, next person ID is `person_000042`, then increment to `43`

### File Permissions & Integrity

- Location: `dataset/id_sequences.json`
- Locking: Protected by `filelock` to prevent race conditions during concurrent access
- Initialization: Created automatically on first use with all counters starting at 1
- Backup: No explicit backup needed (audit trail via `assignment_change_log.json` for assignments)

## Generation Workflow

### Standard Generation (New Entity)

```
1. Acquire lock on id_sequences.json
2. Read current sequence value for entity type
3. Format ID: f"{prefix}_{value:06d}"
4. Increment counter: value + 1
5. Write updated id_sequences.json
6. Release lock
7. Return formatted ID
```

### Example: Creating a new person

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()
person_id = gen.generate_id('person')  # → "person_000001"
person_id = gen.generate_id('person')  # → "person_000002"
```

## Special Cases

### Bulk Import (CSV/Spreadsheet)

When importing existing roster data from spreadsheet:

**Option A: Auto-assign new IDs**
- Strip any existing IDs from import
- Generate new sequential IDs for all imported entities
- Map old → new IDs for reference
- Use case: Initial data migration from legacy system

**Option B: Import with supplied IDs**
- Accept IDs from import file
- Validate format and uniqueness
- Update sequence counters to continue from highest imported ID
- Use case: Restoring from backup, cross-system sync

### Quarter Reset / Data Archival

When archiving a quarter or starting fresh:

**Organization-wide entities (person, role, change):**
- Never reset; maintain continuous historical audit trail

**Quarter-wide entities (service, assign, avail):**
- Option 1: Continue sequence (maintain global uniqueness)
- Option 2: Reset per-quarter sequence (requires quarter-prefixed storage)

**Recommended approach:** Continue sequence globally for consistency and audit trails. Queries filter by `quarter_key` to isolate quarter data.

### Collision Prevention

**Scenario:** Two processes attempt to generate ID simultaneously

**Prevention mechanism:**
- Atomic file lock on `id_sequences.json` during read-update-write
- Uses `filelock` library (cross-platform)
- Timeout: 5 seconds (configurable)

**Fallback:** If lock acquisition times out, raise exception; caller should retry with backoff

### Deletion & Reuse

IDs are **never reused**, even if entity is deleted:

- Deleted person: ID `person_000005` is permanently retired
- Next new person: Gets `person_000043` (or whatever current counter is)
- Rationale: Prevents confusion in audit trails and historical records

## Export & Import Considerations

### Exporting to CSV/DOCX

IDs are included in all exports for traceability:

```csv
person_id,name,role,email,quarter_key
person_000001,John Smith,worship_lead,john@example.com,Q2-2026
person_000002,Mary Lee,piano,mary@example.com,Q2-2026
```

### Importing from Spreadsheet

**With headers:**
```
person_id | name | email
person_000043 | New Person | new@example.com
```

**Without IDs (legacy spreadsheet):**
```
name | email | role
John Smith | john@example.com | worship_lead
Mary Lee | mary@example.com | piano
```

Generate new IDs during import for rows without IDs.

## Configuration

### ID Generator Settings

Location: `src/scheduler_app/config.py`

```python
# ID generation
ID_SEQUENCE_PADDING = 6         # Zero-pad to 6 digits
ID_SEQUENCE_FILE = CONFIG_DIR / "id_sequences.json"
ID_LOCK_TIMEOUT = 5.0           # seconds
ENABLE_ID_VALIDATION = True     # Validate format on import
```

### Custom Prefixes (Advanced)

To add new entity types:

1. Define prefix in `IDGenerator.PREFIXES` dict
2. Initialize counter in `id_sequences.json`
3. Call `IDGenerator.generate_id('new_type')`

```python
# In config.py or IDGenerator class
ENTITY_PREFIXES = {
    'person': 'person',
    'role': 'role',
    'service': 'service',
    'team': 'team',
    'assign': 'assign',
    'avail': 'avail',
    'change': 'change',
    'syncevent': 'syncevent',
    # Add new entities here:
    'custom': 'custom',
}
```

## Examples

### Scenario 1: Initial Setup

**Action:** Launch application for first time

1. `id_sequences.json` is created automatically
2. All counters start at 1
3. First person created: `person_000001`
4. First role created: `role_000001`
5. First service created: `service_000001`

### Scenario 2: Bulk Import

**Action:** Import 30 people from legacy spreadsheet

```
Import file: legacy_roster.csv
Rows: 30 (no IDs in file)

Process:
1. Generate IDs: person_000001 through person_000030
2. Map legacy names → new IDs
3. Store in database
4. id_sequences.json["person"] updated to 31

Result:
- New people can be added starting from person_000031
```

### Scenario 3: Year-End Archival

**Action:** Archive Q4-2025 and start Q1-2026

```
Before:
- id_sequences.json["service"] = 102
- Last service in Q4: service_000102

Process:
1. Q4 data archived to backup
2. Q1 begins; first service created: service_000103
3. id_sequences.json["service"] updated to 104

Result:
- Service IDs remain globally sequential
- Q1 queries filter by quarter_key=Q1-2026
- No ID collision or confusion
```

### Scenario 4: Audit Trail Query

**Action:** Find all changes made to person_000005

```python
from scheduler_app.storage.json_store import JSONDataStore

store = JSONDataStore()
changes = store.get_entity_audit_trail(entity_id='person_000005')

Result: All AssignmentChange records with this person_id, ordered by timestamp
```

## Validation & Constraints

### Format Validation

ID must match pattern: `^[a-z_]{4,}_{1,}[0-9]{6}$`

Valid:
- `person_000001` ✅
- `role_000042` ✅
- `assign_000001` ✅

Invalid:
- `person-000001` ❌ (dash instead of underscore)
- `Person_000001` ❌ (uppercase)
- `person_001` ❌ (insufficient padding)
- `person_0000001` ❌ (too much padding)

### Uniqueness Constraints

- **Within entity type:** ID must be unique (enforced by sequential generation)
- **Across types:** IDs can only be unique within type; `person_000001` ≠ `role_000001`
- **Across quarters:** Service IDs continue sequentially across quarters (no reset)

### Immutability

- Once assigned, an ID never changes
- If entity is updated (name, email, etc.), ID remains the same
- If entity is deleted, ID is archived but never reused

## Performance Notes

- **ID generation:** O(1) — single lock acquisition + file write
- **Concurrent generation:** Safe up to 100+ concurrent requests (filelock handles queuing)
- **Storage:** `id_sequences.json` < 1 KB; negligible impact

## Migration & Backwards Compatibility

### From Auto-Increment DB

If migrating from database system with auto-increment PKs:

1. Export all entities with their original numeric IDs
2. Generate mapping: old_id → new_sequential_id
3. Update all foreign key references
4. Initialize `id_sequences.json` with highest imported ID

### From UUIDs (If Changing Strategy)

If switching from UUID to sequential:

1. Run one-time migration script
2. Assign sequential IDs to all existing entities
3. Update all references in JSON storage
4. Map UUID → sequential ID in export/import bridges
5. Update validation schemas

### Compatibility Mode (Optional)

Support both UUID and sequential IDs during transition:

```python
# Accept either format
if id.startswith('person_'):
    entity_id = id  # Sequential ID
else:
    entity_id = uuid_to_sequential_mapping[id]  # UUID to sequential
```

## Reference Implementation

See `src/scheduler_app/services/id_generator.py` for:
- `IDGenerator` class
- ID generation with locking
- Sequence counter management
- Validation and format checking
- Bulk import helpers

See tests in `tests/unit/test_id_generator.py` for:
- ID format validation
- Sequence counter increments
- Concurrent generation safety
- Import/export round-trips
