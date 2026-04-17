# ID Generation Quick Reference

## Overview

Sequential ID system for all entities in the scheduler. Format: `{prefix}_{sequence:06d}`

Examples: `person_000001`, `service_000042`, `assign_000152`

## Quick Start

```python
from scheduler_app.services.id_generator import IDGenerator

# Initialize
gen = IDGenerator()

# Generate single ID
person_id = gen.generate_id('person')  # → "person_000001"

# Generate batch (more efficient)
service_ids = gen.generate_batch('service', 25)  # → ["service_000001", "service_000002", ...]

# Check current sequence
next_num = gen.get_current_sequence('person')  # → 2 (next to be assigned)
```

## Entity Types

| Type | Prefix | Example | Scope |
|------|--------|---------|-------|
| Person | `person` | `person_000042` | Organization-wide |
| Role | `role` | `role_000008` | Organization-wide |
| Service | `service` | `service_000152` | Quarter-wide |
| Team | `team` | `team_000005` | Organization-wide |
| Assignment | `assign` | `assign_000287` | Quarter-wide |
| Availability | `avail` | `avail_000187` | Quarter-wide |
| Change Log | `change` | `change_000156` | Organization-wide (audit trail) |
| Sync Event | `syncevent` | `syncevent_000023` | Organization-wide |

## Common Tasks

### Creating a New Entity

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

# Create a person
person = {
    'id': gen.generate_id('person'),
    'name': 'John Smith',
    'email': 'john@example.com',
}
```

### Bulk Import with IDs

If importing entities that already have sequential IDs:

```python
from scheduler_app.services.id_generator import IDImporter

importer = IDImporter()

# Your imported data
imported_people = [
    {'id': 'person_000001', 'name': 'Alice'},
    {'id': 'person_000002', 'name': 'Bob'},
    {'id': 'person_000010', 'name': 'Charlie'},  # Gaps OK
]

# Import and update sequence counter
result = importer.import_entities_with_ids(imported_people, 'person')

# Next generated ID will be person_000011
```

### Bulk Import without IDs (Legacy Data)

If importing entities without IDs, auto-generate them:

```python
from scheduler_app.services.id_generator import IDImporter

importer = IDImporter()

# Legacy data without IDs
legacy_people = [
    {'name': 'Alice', 'email': 'alice@example.com'},
    {'name': 'Bob', 'email': 'bob@example.com'},
]

# Import with auto-generated IDs
result = importer.import_entities_without_ids(legacy_people, 'person')

# result[0]['id'] → 'person_000001'
# result[1]['id'] → 'person_000002'
```

### Validate ID Format

```python
from scheduler_app.services.id_generator import IDGenerator

# Check if ID is valid
is_valid = IDGenerator.validate_id_format('person_000001')  # → True
is_valid = IDGenerator.validate_id_format('person_00001')   # → False
```

### Extract Info from ID

```python
from scheduler_app.services.id_generator import IDGenerator

entity_id = 'assign_000152'

# Get entity type
entity_type = IDGenerator.extract_entity_type(entity_id)  # → 'assign'

# Get sequence number
seq_num = IDGenerator.extract_sequence_number(entity_id)  # → 152
```

### Batch ID Generation

More efficient than generating one at a time:

```python
gen = IDGenerator()

# Generate 100 person IDs in one operation
person_ids = gen.generate_batch('person', 100)

# This is more efficient than:
# person_ids = [gen.generate_id('person') for _ in range(100)]
```

### Manually Set Sequence (After Bulk Import)

```python
gen = IDGenerator()

# After importing people with highest ID being person_000050
gen.set_sequence('person', 51)

# Next generated ID will be person_000051
```

## Configuration

### Sequence File

Location: `dataset/id_sequences.json` (created automatically)

```json
{
  "person": 43,
  "role": 9,
  "service": 153,
  "team": 6,
  "assign": 288,
  "avail": 288,
  "change": 157,
  "syncevent": 24
}
```

### Settings (config.py)

```python
ID_SEQUENCE_PADDING = 6         # Zero-pad to 6 digits (person_000001)
ID_LOCK_TIMEOUT = 5.0           # File lock timeout in seconds
ENABLE_ID_VALIDATION = True     # Validate IDs on import
```

## Storage & Persistence

- **File:** `dataset/id_sequences.json`
- **Format:** JSON dictionary
- **Locking:** File-based locking prevents concurrent access issues
- **Atomicity:** Write-then-verify pattern ensures consistency

## Testing

```bash
# Run ID generator tests
pytest tests/unit/test_id_generator.py -v

# Test specific functionality
pytest tests/unit/test_id_generator.py::TestIDGenerator::test_generate_sequential_ids -v

# With coverage
pytest tests/unit/test_id_generator.py --cov=scheduler_app.services.id_generator
```

## Common Patterns

### Pattern: Initialize New Quarter

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

# Service IDs continue sequentially across quarters
# (they are quarter-scoped but globally sequential)
service_id_q1 = gen.generate_id('service')  # → service_000001
service_id_q2 = gen.generate_id('service')  # → service_000002
```

### Pattern: Import External Calendar Data

```python
from scheduler_app.services.id_generator import IDImporter

importer = IDImporter()

# Parse calendar events (external system)
calendar_events = [...]

# Convert to internal representation without IDs
events_no_ids = [
    {'date': e['date'], 'title': e['title']}
    for e in calendar_events
]

# Import with auto-generated IDs
events_with_ids = importer.import_entities_without_ids(events_no_ids, 'syncevent')
```

### Pattern: Export with ID Mapping

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

# When exporting to CSV/Excel
export_data = {
    'people': [
        {'id': person['id'], 'name': person['name'], ...}
        for person in people
    ],
    'assignments': [
        {'id': assign['id'], 'person_id': assign['person_id'], ...}
        for assign in assignments
    ],
}

# Import file includes ID column for re-import
# CSV can be edited in Excel and re-imported with ID preservation
```

## Debugging

### Print Current Sequence State

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()
sequences = gen.get_all_sequences()

for entity_type, next_seq in sequences.items():
    print(f"{entity_type}: next ID is {next_seq:06d}")
```

### Reset All Sequences (Testing Only)

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()
gen.reset_all_sequences()  # Sets all counters back to 1

# WARNING: Only use in testing! Resets can cause ID collisions.
```

### Validate Imported IDs

```python
from scheduler_app.services.id_generator import IDGenerator

# Check if ID is valid before processing
test_ids = ['person_000001', 'person_00001', 'invalid_id']

for test_id in test_ids:
    if IDGenerator.validate_id_format(test_id):
        print(f"✓ {test_id}")
    else:
        print(f"✗ {test_id} (invalid format)")
```

## Error Handling

### ID Generation Fails (Lock Timeout)

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

try:
    person_id = gen.generate_id('person')
except RuntimeError as e:
    # Another process is accessing the ID file
    print(f"Failed to generate ID: {e}")
    # Retry with exponential backoff
```

### Invalid Entity Type

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

try:
    bad_id = gen.generate_id('unknown_type')
except ValueError as e:
    print(f"Invalid entity type: {e}")
    # Valid types: person, role, service, team, assign, avail, change, syncevent
```

### Invalid ID Format During Import

```python
from scheduler_app.services.id_generator import IDImporter

importer = IDImporter()

entities = [
    {'id': 'person-000001', 'name': 'Alice'},  # Wrong separator!
]

try:
    result = importer.import_entities_with_ids(entities, 'person')
except ValueError as e:
    print(f"Invalid ID format in import: {e}")
    # Format must be: prefix_NNNNNN (6 digits, underscore separator)
```

## Performance Notes

- **Single ID generation:** ~1-5 ms (includes file lock acquisition)
- **Batch ID generation:** ~1-5 ms for any batch size (lock acquired once)
- **File size:** `id_sequences.json` < 1 KB
- **Recommended batch size:** 10-100 for bulk operations

## Architecture

### How It Works

1. **Sequence File:** `dataset/id_sequences.json` stores next ID to assign for each type
2. **File Locking:** `FileLock` prevents simultaneous writes from multiple processes
3. **Atomic Update:** Read → Increment → Write in locked section
4. **Validation:** Format validation on import to catch ID conflicts early

### Thread Safety

- Safe for concurrent access within same Python process (GIL)
- Safe for concurrent access across multiple processes (file lock)
- Locks are non-blocking with 5-second timeout

### Data Integrity

- Sequence never skips (no ID gaps within a type, except planned imports)
- No ID reuse (deleted entities keep their ID retired)
- Immutable audit trail (all changes logged in assignment_change_log.json)

## Related Files

- **Configuration:** [config.py](../src/scheduler_app/config.py)
- **Detailed Spec:** [id_generation_conventions.md](id_generation_conventions.md)
- **Tests:** [test_id_generator.py](../tests/unit/test_id_generator.py)
- **Storage:** [json_store.py](../src/scheduler_app/storage/json_store.py) (uses IDs)
- **Models:** [entities.py](../src/scheduler_app/models/entities.py) (includes 'id' field)
