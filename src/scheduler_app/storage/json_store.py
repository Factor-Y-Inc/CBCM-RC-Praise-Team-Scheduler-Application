"""JSON-based data storage service with CRUD operations and atomicity guarantees."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional
import logging

import orjson
from filelock import FileLock, Timeout

from scheduler_app.config import DATASET_DIR, DATASET_FILES

logger = logging.getLogger(__name__)


class IntegrityError(Exception):
    """Raised when relational integrity checks fail."""


class NotFoundException(Exception):
    """Raised when entity not found."""
    pass


class FileOperationError(Exception):
    """Raised when file operation fails."""
    pass


def _default_serializer(value: Any) -> str:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(f"Unsupported type for JSON serialization: {type(value)!r}")


class JSONDataStore:
    """JSON-based data store with atomic writes, file locking, and ID-based lookups.
    
    Provides CRUD operations for all entity types with:
    - File-based locking for concurrent access safety
    - Atomic writes with temp-file pattern
    - ID-based lookups and filtering
    - Data validation with foreign key checks
    - Audit trail support for changes
    """
    
    def __init__(self, dataset_dir: Path | None = None, lock_timeout: float = 5.0) -> None:
        self.dataset_dir = dataset_dir or DATASET_DIR
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        self.lock_timeout = lock_timeout
    
    def path_for(self, collection: str) -> Path:
        """Get full path for collection file."""
        if collection not in DATASET_FILES:
            raise KeyError(f"Unknown collection: {collection}")
        return self.dataset_dir / DATASET_FILES[collection]
    
    def lock_path(self, collection: str) -> Path:
        """Get full path for collection lock file."""
        return Path(str(self.path_for(collection)) + ".lock")

    def read(self, collection: str) -> Any:
        """Read all data from collection."""
        path = self.path_for(collection)
        if not path.exists():
            return {} if collection == "settings" else []
        data = path.read_bytes()
        return orjson.loads(data) if data else ({} if collection == "settings" else [])

    def write(self, collection: str, payload: Any) -> None:
        """Write all data to collection with atomic operation."""
        path = self.path_for(collection)
        lock = FileLock(str(path) + ".lock", timeout=self.lock_timeout)
        
        try:
            with lock:
                temp_path = path.with_suffix(path.suffix + ".tmp")
                temp_path.write_bytes(
                    orjson.dumps(payload, option=orjson.OPT_INDENT_2, default=_default_serializer)
                )
                temp_path.replace(path)
                logger.debug(f"Wrote {collection}")
        except Timeout:
            raise FileOperationError(
                f"Failed to acquire lock on {collection} within {self.lock_timeout}s"
            )
    
    # ===== CRUD Operations =====
    
    def create(self, collection: str, entity: dict[str, Any]) -> dict[str, Any]:
        """Create new entity in collection."""
        if 'id' not in entity:
            raise IntegrityError(f"Entity must have 'id' field")
        
        entity_id = entity['id']
        now = datetime.now().isoformat()
        if 'created_at' not in entity:
            entity['created_at'] = now
        if 'updated_at' not in entity:
            entity['updated_at'] = now
        
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} must be a list")
        
        if any(e.get('id') == entity_id for e in entities):
            raise IntegrityError(f"Entity with id '{entity_id}' already exists")
        
        entities.append(entity)
        self.write(collection, entities)
        logger.debug(f"Created {collection}/{entity_id}")
        return entity
    
    def get_by_id(self, collection: str, entity_id: str) -> dict[str, Any]:
        """Get entity by ID."""
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} is not a list")
        
        for entity in entities:
            if entity.get('id') == entity_id:
                return entity
        
        raise NotFoundException(f"Entity {collection}/{entity_id} not found")
    
    def get_all(self, collection: str) -> list[dict[str, Any]]:
        """Get all entities in collection."""
        entities = self.read(collection)
        return entities if isinstance(entities, list) else []
    
    def get_by_field(self, collection: str, field: str, value: Any) -> list[dict[str, Any]]:
        """Filter entities by field value."""
        entities = self.get_all(collection)
        return [e for e in entities if e.get(field) == value]
    
    def get_by_fields(self, collection: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
        """Filter entities by multiple fields (AND logic)."""
        entities = self.get_all(collection)
        for field, value in filters.items():
            entities = [e for e in entities if e.get(field) == value]
        return entities
    
    def update(self, collection: str, entity_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        """Update entity fields."""
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} is not a list")
        
        if 'id' in updates or 'created_at' in updates:
            raise IntegrityError("Cannot modify 'id' or 'created_at'")
        
        found = False
        for entity in entities:
            if entity.get('id') == entity_id:
                entity.update(updates)
                entity['updated_at'] = datetime.now().isoformat()
                found = True
                break
        
        if not found:
            raise NotFoundException(f"Entity {collection}/{entity_id} not found")
        
        self.write(collection, entities)
        logger.debug(f"Updated {collection}/{entity_id}")
        return entity
    
    def delete(self, collection: str, entity_id: str, soft: bool = False) -> None:
        """Delete entity (hard or soft)."""
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} is not a list")
        
        found = False
        if soft:
            for entity in entities:
                if entity.get('id') == entity_id:
                    entity['deleted_at'] = datetime.now().isoformat()
                    found = True
                    break
        else:
            original_len = len(entities)
            entities = [e for e in entities if e.get('id') != entity_id]
            found = len(entities) < original_len
        
        if not found:
            raise NotFoundException(f"Entity {collection}/{entity_id} not found")
        
        self.write(collection, entities)
        logger.debug(f"Deleted {collection}/{entity_id} (soft={soft})")
    
    # ===== Bulk Operations =====
    
    def create_many(self, collection: str, entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Create multiple entities."""
        if not entities:
            return []
        
        ids = set()
        for entity in entities:
            if 'id' not in entity:
                raise IntegrityError(f"Entity missing 'id' field")
            if entity['id'] in ids:
                raise IntegrityError(f"Duplicate ID in batch: {entity['id']}")
            ids.add(entity['id'])
        
        existing = self.read(collection)
        if not isinstance(existing, list):
            raise IntegrityError(f"{collection} is not a list")
        
        existing_ids = {e.get('id') for e in existing}
        for entity_id in ids:
            if entity_id in existing_ids:
                raise IntegrityError(f"Entity {entity_id} already exists")
        
        now = datetime.now().isoformat()
        for entity in entities:
            if 'created_at' not in entity:
                entity['created_at'] = now
            if 'updated_at' not in entity:
                entity['updated_at'] = now
        
        all_entities = existing + entities
        self.write(collection, all_entities)
        logger.debug(f"Created {len(entities)} in {collection}")
        return entities
    
    def update_many(self, collection: str, updates_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Update multiple entities."""
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} is not a list")
        
        entity_map = {e.get('id'): e for e in entities}
        updated_list = []
        
        for updates in updates_list:
            if 'id' not in updates:
                raise IntegrityError("Update must have 'id'")
            
            entity_id = updates['id']
            if entity_id not in entity_map:
                raise NotFoundException(f"Entity {entity_id} not found")
            
            entity = entity_map[entity_id]
            for key, value in updates.items():
                if key not in ('id', 'created_at'):
                    entity[key] = value
            
            entity['updated_at'] = datetime.now().isoformat()
            updated_list.append(entity)
        
        self.write(collection, entities)
        logger.debug(f"Updated {len(updates_list)} in {collection}")
        return updated_list
    
    def delete_many(self, collection: str, entity_ids: list[str], soft: bool = False) -> None:
        """Delete multiple entities."""
        entities = self.read(collection)
        if not isinstance(entities, list):
            raise IntegrityError(f"{collection} is not a list")
        
        ids_to_delete = set(entity_ids)
        
        if soft:
            now = datetime.now().isoformat()
            for entity in entities:
                if entity.get('id') in ids_to_delete:
                    entity['deleted_at'] = now
        else:
            entities = [e for e in entities if e.get('id') not in ids_to_delete]
        
        self.write(collection, entities)
        logger.debug(f"Deleted {len(entity_ids)} in {collection} (soft={soft})")
    
    # ===== Specialized Queries =====
    
    def get_assignments_for_service(self, service_id: str) -> list[dict[str, Any]]:
        """Get all assignments for a service."""
        return self.get_by_field('assignments', 'service_id', service_id)
    
    def get_assignments_for_person(self, person_id: str) -> list[dict[str, Any]]:
        """Get all assignments for a person."""
        return self.get_by_field('assignments', 'person_id', person_id)
    
    def get_assignments_for_quarter(self, quarter_key: str) -> list[dict[str, Any]]:
        """Get all assignments in a quarter."""
        return self.get_by_field('assignments', 'quarter_key', quarter_key)
    
    def get_services_for_quarter(self, quarter_key: str) -> list[dict[str, Any]]:
        """Get all services in a quarter."""
        return self.get_by_field('services', 'quarter_key', quarter_key)
    
    def get_availability_for_person(self, person_id: str, quarter_key: Optional[str] = None) -> list[dict[str, Any]]:
        """Get availability records for a person."""
        records = self.get_by_field('availability', 'person_id', person_id)
        if quarter_key:
            records = [r for r in records if r.get('quarter_key') == quarter_key]
        return records
    
    def get_audit_trail(self, entity_id: str) -> list[dict[str, Any]]:
        """Get change log for an entity."""
        changes = self.get_by_field('assignment_change_log', 'entity_id', entity_id)
        return sorted(changes, key=lambda x: x.get('timestamp', ''))

    def load_all(self) -> dict[str, Any]:
        return {key: self.read(key) for key in DATASET_FILES}

    def validate_integrity(self, state: dict[str, Any]) -> None:
        people_ids = {row["person_id"] for row in state["people"]}
        role_ids = {row["role_id"] for row in state["roles"]}
        service_ids = {row["service_id"] for row in state["services"]}
        team_ids = {row["team_id"] for row in state["teams"]}

        active_emails: set[str] = set()
        for person in state["people"]:
            email = person["email"].strip().lower()
            if person.get("status", "active") == "active":
                if email in active_emails:
                    raise IntegrityError(f"Duplicate active email: {email}")
                active_emails.add(email)

            for role_id in person.get("role_eligibility", []):
                if role_id not in role_ids:
                    raise IntegrityError(
                        f"Person {person['person_id']} references missing role {role_id}"
                    )

            for team_id in person.get("default_team_ids", []):
                if team_id not in team_ids:
                    raise IntegrityError(
                        f"Person {person['person_id']} references missing team {team_id}"
                    )

        seen_availability: set[tuple[str, str]] = set()
        for row in state["availability"]:
            key = (row["service_id"], row["person_id"])
            if key in seen_availability:
                raise IntegrityError(f"Duplicate availability key: {key}")
            seen_availability.add(key)

            if row["service_id"] not in service_ids:
                raise IntegrityError(f"Availability references missing service {row['service_id']}")
            if row["person_id"] not in people_ids:
                raise IntegrityError(f"Availability references missing person {row['person_id']}")

        role_limits = {role["role_id"]: role.get("max_people", 1) for role in state["roles"]}
        occupancy: dict[tuple[str, str], int] = {}

        for row in state["assignments"]:
            if row["service_id"] not in service_ids:
                raise IntegrityError(f"Assignment references missing service {row['service_id']}")
            if row["person_id"] not in people_ids:
                raise IntegrityError(f"Assignment references missing person {row['person_id']}")
            if row["role_id"] not in role_ids:
                raise IntegrityError(f"Assignment references missing role {row['role_id']}")

            slot = (row["service_id"], row["role_id"])
            occupancy[slot] = occupancy.get(slot, 0) + 1

        for (service_id, role_id), count in occupancy.items():
            max_people = role_limits.get(role_id, 1)
            if count > max_people:
                raise IntegrityError(
                    f"Role capacity exceeded for service={service_id}, role={role_id}: {count}>{max_people}"
                )

    def write_all(self, state: dict[str, Any]) -> None:
        self.validate_integrity(state)
        for collection, payload in state.items():
            self.write(collection, payload)
