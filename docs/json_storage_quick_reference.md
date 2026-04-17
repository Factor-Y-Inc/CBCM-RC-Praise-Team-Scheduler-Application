# JSON Storage Quick Reference

## Overview

`JSONDataStore` provides a lightweight, file-based persistence layer with:
- **CRUD operations** (Create, Read, Update, Delete)
- **ID-based lookups** (get by single ID, filter by fields)
- **Bulk operations** (create/update/delete many at once)
- **Atomic writes** (temp file + rename pattern prevents corruption)
- **File locking** (safe for concurrent access)
- **Specialized queries** (assignments, availability, audit trails)

## Quick Start

```python
from pathlib import Path
from scheduler_app.storage.json_store import JSONDataStore

# Initialize
store = JSONDataStore(dataset_dir=Path('dataset'))

# Create entity
person = store.create('people', {
    'id': 'person_000001',
    'name': 'John Smith',
    'email': 'john@example.com'
})

# Read entity
john = store.get_by_id('people', 'person_000001')

# Update entity
store.update('people', 'person_000001', {'email': 'john.new@example.com'})

# Delete entity (hard)
store.delete('people', 'person_000001', soft=False)

# Delete entity (soft - marks with deleted_at)
store.delete('people', 'person_000001', soft=True)
```

## Collections

All data is stored in collections (JSON files):

| Collection | File | Purpose |
|-----------|------|---------|
| `people` | people.json | Person master records |
| `roles` | roles.json | Role definitions |
| `services` | services.json | Scheduled services |
| `teams` | teams.json | Team groupings |
| `assignments` | assignments.json | Person-service role assignments |
| `availability` | availability.json | Person availability per service |
| `assignment_change_log` | assignment_change_log.json | Audit trail of changes |
| `calendar_sync_state` | calendar_sync_state.json | Google Calendar sync metadata |
| `settings` | settings.json | Global app settings |

## CRUD Operations

### Create

```python
# Single entity
person = store.create('people', {
    'id': 'person_000001',
    'name': 'Alice',
    'email': 'alice@example.com'
})

# Multiple entities
people = store.create_many('people', [
    {'id': 'person_000001', 'name': 'Alice'},
    {'id': 'person_000002', 'name': 'Bob'},
])
```

**Requirements:**
- Entity must have `id` field (string)
- IDs must be unique within collection
- `created_at` and `updated_at` added automatically

### Read

```python
# Get single entity by ID
person = store.get_by_id('people', 'person_000001')

# Get all entities
all_people = store.get_all('people')

# Filter by field
active = store.get_by_field('people', 'status', 'active')

# Filter by multiple fields (AND logic)
results = store.get_by_fields('assignments', {
    'person_id': 'person_000001',
    'quarter_key': 'Q2-2026'
})
```

**Exceptions:**
- `NotFoundException`: Entity not found
- `IntegrityError`: Invalid collection type

### Update

```python
# Update single entity
updated = store.update('people', 'person_000001', {
    'email': 'alice.new@example.com',
    'status': 'inactive'
})

# Update multiple entities
updated_list = store.update_many('people', [
    {'id': 'person_000001', 'status': 'inactive'},
    {'id': 'person_000002', 'status': 'inactive'},
])
```

**Restrictions:**
- Cannot modify `id` or `created_at`
- `updated_at` automatically updated to current time
- Entity must exist

### Delete

```python
# Hard delete (remove completely)
store.delete('people', 'person_000001', soft=False)

# Soft delete (mark with deleted_at timestamp)
store.delete('people', 'person_000001', soft=True)

# Delete multiple
store.delete_many('people', ['person_000001', 'person_000002'], soft=False)
```

**Soft vs Hard Delete:**
- **Hard delete**: Entity completely removed from JSON file
- **Soft delete**: Entity preserved with `deleted_at` timestamp (for audit trails)

## Filtering & Querying

### Single Field Filter

```python
# Get all assignments for a person
assignments = store.get_by_field('assignments', 'person_id', 'person_000001')

# Get all entities with status='active'
active = store.get_by_field('people', 'status', 'active')
```

### Multiple Field Filter (AND Logic)

```python
# Get assignments for person in specific quarter
results = store.get_by_fields('assignments', {
    'person_id': 'person_000001',
    'quarter_key': 'Q2-2026'
})

# Returns only assignments matching ALL conditions
```

### Specialized Queries

```python
# Get all assignments for a service
assignments = store.get_assignments_for_service('service_000001')

# Get all assignments for a person
assignments = store.get_assignments_for_person('person_000001')

# Get all assignments in a quarter
assignments = store.get_assignments_for_quarter('Q2-2026')

# Get all services in a quarter
services = store.get_services_for_quarter('Q2-2026')

# Get availability for person (all quarters)
avail = store.get_availability_for_person('person_000001')

# Get availability for person in specific quarter
avail = store.get_availability_for_person('person_000001', quarter_key='Q2-2026')

# Get audit trail for entity
changes = store.get_audit_trail('person_000001')
# Returns sorted by timestamp
```

## Bulk Operations

### Create Many

```python
# More efficient than creating one at a time
people = store.create_many('people', [
    {'id': 'person_000001', 'name': 'Alice'},
    {'id': 'person_000002', 'name': 'Bob'},
    {'id': 'person_000003', 'name': 'Charlie'},
])
```

**Benefits:**
- Single lock acquisition (faster for many entities)
- Atomic operation (all or nothing)
- Better for imports

### Update Many

```python
# Update multiple entities
updated = store.update_many('people', [
    {'id': 'person_000001', 'status': 'inactive'},
    {'id': 'person_000002', 'email': 'bob.new@example.com'},
])
```

### Delete Many

```python
# Delete multiple at once
store.delete_many('people', [
    'person_000001',
    'person_000002',
    'person_000003'
], soft=False)
```

## Data Integrity

### Foreign Key Validation

```python
# Check if referenced entity exists
from scheduler_app.storage.json_store import JSONDataStore

store = JSONDataStore()

# Validate an assignment references existing person and service
try:
    person = store.get_by_id('people', 'person_000001')
    service = store.get_by_id('services', 'service_000001')
except NotFoundException as e:
    print(f"Invalid reference: {e}")
```

### Constraints

Built-in validation:
- **Unique IDs**: No duplicate IDs within collection
- **Non-null required fields**: ID is always required
- **Immutable fields**: `id` and `created_at` cannot be modified

Enforced by existing `validate_integrity()` method:
- Email uniqueness among active people
- Role existence in person eligibility
- Team existence in person team assignments
- Service/person/role existence in assignments
- Role capacity limits not exceeded

## Timestamps

Automatic timestamp management:

```python
# Create adds both
entity = store.create('people', {'id': 'person_000001', 'name': 'Alice'})
# entity['created_at'] = '2026-04-17T10:30:45.123456'
# entity['updated_at'] = '2026-04-17T10:30:45.123456'

# Update changes updated_at only
updated = store.update('people', 'person_000001', {'name': 'Alice Smith'})
# updated['created_at'] unchanged
# updated['updated_at'] = '2026-04-17T15:45:30.987654'
```

Format: ISO 8601 (`YYYY-MM-DDTHH:MM:SS.ffffff`)

## Soft vs Hard Delete

### Soft Delete (Recommended for Audit Trails)

```python
store.delete('people', 'person_000001', soft=True)

# Entity is marked, not removed
entity = store.get_by_id('people', 'person_000001')
# entity['deleted_at'] = '2026-04-17T16:00:00.123456'
# Other fields unchanged

# Can be filtered out in queries
active = [e for e in store.get_all('people') if 'deleted_at' not in e]
```

**Use when:**
- Audit trail important (person, role, change logs)
- Data may be needed for historical reports
- Reversible deletion desired

### Hard Delete (Complete Removal)

```python
store.delete('people', 'person_000001', soft=False)

# Entity completely removed
try:
    store.get_by_id('people', 'person_000001')
except NotFoundException:
    print("Person deleted")  # This runs
```

**Use when:**
- Data not needed (e.g., test records)
- File size matters
- Privacy/compliance requires removal

## Configuration

### Initialization

```python
from pathlib import Path
from scheduler_app.storage.json_store import JSONDataStore

# Default (uses config.DATASET_DIR)
store = JSONDataStore()

# Custom directory
store = JSONDataStore(dataset_dir=Path('/custom/dataset'))

# Custom lock timeout
store = JSONDataStore(
    dataset_dir=Path('dataset'),
    lock_timeout=10.0  # seconds
)
```

### Lock Timeout

Default: 5 seconds

```python
# Increase timeout for slow systems or high concurrency
store = JSONDataStore(lock_timeout=10.0)

# Decrease for fail-fast behavior
store = JSONDataStore(lock_timeout=2.0)
```

## Error Handling

```python
from scheduler_app.storage.json_store import (
    JSONDataStore,
    NotFoundException,
    IntegrityError,
    FileOperationError
)

store = JSONDataStore()

try:
    # Try to get person
    person = store.get_by_id('people', 'person_999')
except NotFoundException:
    print("Person not found")

try:
    # Try to create duplicate
    store.create('people', {'id': 'person_000001', 'name': 'Alice'})
    store.create('people', {'id': 'person_000001', 'name': 'Bob'})  # Fails
except IntegrityError as e:
    print(f"Integrity error: {e}")

try:
    # File operation fails
    store.update('unknown_collection', 'id_001', {'name': 'Bob'})
except FileOperationError as e:
    print(f"File error: {e}")
```

## Common Patterns

### Import Data Without IDs

```python
from scheduler_app.services.id_generator import IDGenerator

gen = IDGenerator()

# Legacy data (no IDs)
legacy_people = [
    {'name': 'Alice', 'email': 'alice@example.com'},
    {'name': 'Bob', 'email': 'bob@example.com'},
]

# Add IDs
for person in legacy_people:
    person['id'] = gen.generate_id('person')

# Create in store
store.create_many('people', legacy_people)
```

### Filter Active Entities

```python
# Get all active people (exclude soft-deleted)
all_people = store.get_all('people')
active_people = [p for p in all_people if 'deleted_at' not in p]
```

### Update Status Batch

```python
# Set all people in team to inactive
team_members = store.get_by_field('people', 'team', 'worship_team')
updates = [
    {'id': p['id'], 'status': 'inactive'}
    for p in team_members
]
store.update_many('people', updates)
```

### Get Person with Assignments

```python
person_id = 'person_000001'
person = store.get_by_id('people', person_id)
assignments = store.get_assignments_for_person(person_id)

result = {
    **person,
    'assignments': assignments,
    'assignment_count': len(assignments),
}
```

### Quarter-Scoped Operations

```python
quarter_key = 'Q2-2026'

# All services in quarter
services = store.get_services_for_quarter(quarter_key)

# All assignments in quarter
assignments = store.get_assignments_for_quarter(quarter_key)

# Availability for person in quarter
avail = store.get_availability_for_person('person_000001', quarter_key=quarter_key)
```

## Performance Notes

- **Single operations**: ~5-10ms (includes file lock)
- **Bulk operations**: ~10-20ms for 100+ entities (single lock acquisition)
- **Queries**: ~1-5ms (in-memory filtering on loaded data)
- **File size**: Typical quarter ~100-200 KB (assignments, services)

**Optimization tips:**
- Use `create_many()` instead of loop of `create()`
- Use `update_many()` instead of loop of `update()`
- Cache results if doing repeated queries on same data
- Filter in-memory after `.get_all()` for small result sets

## Testing

```bash
# Run JSON store tests
pytest tests/unit/test_json_store.py -v

# Run specific test
pytest tests/unit/test_json_store.py::TestCRUDOperations::test_create_entity -v

# With coverage
pytest tests/unit/test_json_store.py --cov=scheduler_app.storage.json_store
```

## Related Files

- **Implementation:** [json_store.py](../src/scheduler_app/storage/json_store.py)
- **Tests:** [test_json_store.py](../tests/unit/test_json_store.py)
- **Configuration:** [config.py](../src/scheduler_app/config.py) (DATASET_DIR, DATASET_FILES)
- **ID Generation:** [id_generator.py](../src/scheduler_app/services/id_generator.py)
- **Models:** [entities.py](../src/scheduler_app/models/entities.py) (planned)
