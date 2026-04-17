"""ID generation service for sequential entity IDs with optional prefixes."""

import json
from pathlib import Path
from typing import Dict, Optional, List
from filelock import FileLock, Timeout
import re
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class IDGenerator:
    """Generate sequential IDs for all entity types.
    
    Format: {prefix}_{sequence:06d}
    Examples: person_000001, service_000042, assign_000287
    
    Thread-safe with file locking to prevent ID collisions.
    """
    
    # Entity type to prefix mapping
    ENTITY_PREFIXES = {
        'person': 'person',
        'role': 'role',
        'service': 'service',
        'team': 'team',
        'assign': 'assign',
        'avail': 'avail',
        'change': 'change',
        'syncevent': 'syncevent',
    }
    
    # ID format validation pattern
    ID_PATTERN = re.compile(r'^[a-z_]{3,}_{1}[0-9]{6}$')
    
    # Configuration
    SEQUENCE_PADDING = 6  # Zero-pad to 6 digits
    LOCK_TIMEOUT = 5.0    # seconds
    
    def __init__(self, sequence_file: Optional[Path] = None):
        """Initialize ID generator.
        
        Args:
            sequence_file: Path to id_sequences.json. If None, uses default from config.
        """
        if sequence_file is None:
            from scheduler_app.config import CONFIG_DIR
            sequence_file = CONFIG_DIR / 'id_sequences.json'
        
        self.sequence_file = Path(sequence_file)
        self.lock_file = Path(str(sequence_file) + '.lock')
        
        # Ensure sequence file exists
        self._ensure_initialized()
    
    def _ensure_initialized(self) -> None:
        """Create id_sequences.json if it doesn't exist."""
        if self.sequence_file.exists():
            return
        
        # Create parent directory if needed
        self.sequence_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize with all entity types starting at 1
        initial_state = {prefix: 1 for prefix in self.ENTITY_PREFIXES.values()}
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                self.sequence_file.write_text(json.dumps(initial_state, indent=2))
                logger.info(f"Initialized ID sequences: {self.sequence_file}")
        except Timeout:
            raise RuntimeError(f"Failed to acquire lock on {self.sequence_file} within {self.LOCK_TIMEOUT}s")
    
    def generate_id(self, entity_type: str) -> str:
        """Generate next sequential ID for entity type.
        
        Args:
            entity_type: Type of entity ('person', 'service', 'assign', etc.)
        
        Returns:
            Formatted ID string (e.g., 'person_000001')
        
        Raises:
            ValueError: If entity_type is not recognized
            RuntimeError: If file lock cannot be acquired
        """
        if entity_type not in self.ENTITY_PREFIXES:
            raise ValueError(
                f"Unknown entity type '{entity_type}'. "
                f"Valid types: {', '.join(self.ENTITY_PREFIXES.keys())}"
            )
        
        prefix = self.ENTITY_PREFIXES[entity_type]
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                # Read current state
                sequences = json.loads(self.sequence_file.read_text())
                
                # Get next sequence number
                next_num = sequences[prefix]
                
                # Format ID
                new_id = f"{prefix}_{next_num:0{self.SEQUENCE_PADDING}d}"
                
                # Increment counter
                sequences[prefix] = next_num + 1
                
                # Write updated state
                self.sequence_file.write_text(json.dumps(sequences, indent=2))
                
                logger.debug(f"Generated ID: {new_id}")
                return new_id
        
        except Timeout:
            raise RuntimeError(
                f"Failed to acquire lock on {self.sequence_file} within {self.LOCK_TIMEOUT}s. "
                f"Another process may be accessing IDs."
            )
        except Exception as e:
            logger.error(f"Error generating ID for {entity_type}: {e}")
            raise
    
    def generate_batch(self, entity_type: str, count: int) -> List[str]:
        """Generate multiple IDs for same entity type in single operation.
        
        More efficient than calling generate_id() multiple times.
        
        Args:
            entity_type: Type of entity
            count: Number of IDs to generate
        
        Returns:
            List of formatted ID strings
        """
        if entity_type not in self.ENTITY_PREFIXES:
            raise ValueError(f"Unknown entity type '{entity_type}'")
        
        if count < 1:
            raise ValueError(f"Count must be >= 1, got {count}")
        
        prefix = self.ENTITY_PREFIXES[entity_type]
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                # Read current state
                sequences = json.loads(self.sequence_file.read_text())
                
                # Generate IDs
                start_num = sequences[prefix]
                new_ids = [
                    f"{prefix}_{(start_num + i):0{self.SEQUENCE_PADDING}d}"
                    for i in range(count)
                ]
                
                # Update counter
                sequences[prefix] = start_num + count
                
                # Write updated state
                self.sequence_file.write_text(json.dumps(sequences, indent=2))
                
                logger.debug(f"Generated {count} IDs for {entity_type}: {new_ids[0]} to {new_ids[-1]}")
                return new_ids
        
        except Timeout:
            raise RuntimeError(
                f"Failed to acquire lock on {self.sequence_file} within {self.LOCK_TIMEOUT}s"
            )
        except Exception as e:
            logger.error(f"Error generating batch IDs for {entity_type}: {e}")
            raise
    
    def get_current_sequence(self, entity_type: str) -> int:
        """Get the next sequence number that will be assigned.
        
        Args:
            entity_type: Type of entity
        
        Returns:
            Next sequence number (not the ID string)
        """
        if entity_type not in self.ENTITY_PREFIXES:
            raise ValueError(f"Unknown entity type '{entity_type}'")
        
        prefix = self.ENTITY_PREFIXES[entity_type]
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                sequences = json.loads(self.sequence_file.read_text())
                return sequences[prefix]
        except Timeout:
            raise RuntimeError(f"Failed to acquire lock on {self.sequence_file}")
    
    def set_sequence(self, entity_type: str, next_num: int) -> None:
        """Manually set next sequence number for entity type.
        
        Use case: After bulk import, set counter to continue from highest imported ID.
        
        Args:
            entity_type: Type of entity
            next_num: Next sequence number to assign (must be positive)
        
        Raises:
            ValueError: If next_num <= 0
        """
        if entity_type not in self.ENTITY_PREFIXES:
            raise ValueError(f"Unknown entity type '{entity_type}'")
        
        if next_num < 1:
            raise ValueError(f"Sequence must be >= 1, got {next_num}")
        
        prefix = self.ENTITY_PREFIXES[entity_type]
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                sequences = json.loads(self.sequence_file.read_text())
                old_value = sequences[prefix]
                sequences[prefix] = next_num
                self.sequence_file.write_text(json.dumps(sequences, indent=2))
                logger.info(f"Updated {prefix} sequence: {old_value} → {next_num}")
        except Timeout:
            raise RuntimeError(f"Failed to acquire lock on {self.sequence_file}")
    
    def reset_all_sequences(self) -> None:
        """Reset all sequence counters to 1.
        
        WARNING: Only use during initial setup or testing. This can cause ID collisions.
        """
        initial_state = {prefix: 1 for prefix in self.ENTITY_PREFIXES.values()}
        
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                self.sequence_file.write_text(json.dumps(initial_state, indent=2))
                logger.warning("Reset all ID sequences to 1")
        except Timeout:
            raise RuntimeError(f"Failed to acquire lock on {self.sequence_file}")
    
    def get_all_sequences(self) -> Dict[str, int]:
        """Get all current sequence numbers.
        
        Returns:
            Dictionary mapping entity type to next sequence number
        """
        try:
            with FileLock(str(self.lock_file), timeout=self.LOCK_TIMEOUT):
                return json.loads(self.sequence_file.read_text())
        except Timeout:
            raise RuntimeError(f"Failed to acquire lock on {self.sequence_file}")
    
    @staticmethod
    def validate_id_format(entity_id: str) -> bool:
        """Check if ID matches the expected format.
        
        Args:
            entity_id: ID string to validate
        
        Returns:
            True if format is valid
        """
        return bool(IDGenerator.ID_PATTERN.match(entity_id))
    
    @staticmethod
    def extract_sequence_number(entity_id: str) -> Optional[int]:
        """Extract sequence number from formatted ID.
        
        Args:
            entity_id: Formatted ID (e.g., 'person_000042')
        
        Returns:
            Sequence number as integer, or None if invalid format
        """
        if not IDGenerator.validate_id_format(entity_id):
            return None
        
        # Extract numeric part after underscore
        parts = entity_id.rsplit('_', 1)
        if len(parts) == 2:
            try:
                return int(parts[1])
            except ValueError:
                return None
        return None
    
    @staticmethod
    def extract_entity_type(entity_id: str) -> Optional[str]:
        """Extract entity type prefix from formatted ID.
        
        Args:
            entity_id: Formatted ID (e.g., 'person_000042')
        
        Returns:
            Entity type prefix, or None if invalid format
        """
        if not IDGenerator.validate_id_format(entity_id):
            return None
        
        # Extract prefix part before last underscore
        parts = entity_id.rsplit('_', 1)
        if len(parts) == 2:
            return parts[0]
        return None


class IDImporter:
    """Import entities with sequential IDs and update sequence counters.
    
    Handles CSV/spreadsheet imports with and without existing IDs.
    """
    
    def __init__(self, id_generator: Optional[IDGenerator] = None):
        """Initialize importer.
        
        Args:
            id_generator: IDGenerator instance. If None, creates new one.
        """
        self.id_gen = id_generator or IDGenerator()
    
    def import_entities_with_ids(self, entities: List[Dict], entity_type: str) -> List[Dict]:
        """Import entities that already have IDs, updating sequence counters.
        
        Validates all IDs before importing. Updates sequence counter to continue from max ID.
        
        Args:
            entities: List of entity dicts with 'id' field
            entity_type: Type of entities being imported
        
        Returns:
            List of entities (validated and ready for storage)
        
        Raises:
            ValueError: If any ID is invalid format or duplicate
        """
        if not entities:
            return []
        
        # Validate and extract IDs
        imported_ids = []
        max_sequence = 0
        
        for entity in entities:
            if 'id' not in entity:
                raise ValueError(f"Entity missing 'id' field: {entity}")
            
            entity_id = entity['id']
            
            # Validate format
            if not IDGenerator.validate_id_format(entity_id):
                raise ValueError(f"Invalid ID format: '{entity_id}'")
            
            # Validate entity type prefix
            extracted_type = IDGenerator.extract_entity_type(entity_id)
            if extracted_type != self.id_gen.ENTITY_PREFIXES[entity_type]:
                raise ValueError(
                    f"ID type mismatch: '{entity_id}' is type '{extracted_type}', "
                    f"expected '{self.id_gen.ENTITY_PREFIXES[entity_type]}'"
                )
            
            # Check for duplicates
            if entity_id in imported_ids:
                raise ValueError(f"Duplicate ID in import: {entity_id}")
            
            imported_ids.append(entity_id)
            
            # Track max sequence
            seq_num = IDGenerator.extract_sequence_number(entity_id)
            if seq_num and seq_num > max_sequence:
                max_sequence = seq_num
        
        # Update sequence counter to continue from max imported ID
        next_sequence = max_sequence + 1
        self.id_gen.set_sequence(entity_type, next_sequence)
        logger.info(f"Imported {len(entities)} {entity_type} entities. Next ID: {next_sequence:06d}")
        
        return entities
    
    def import_entities_without_ids(self, entities: List[Dict], entity_type: str) -> List[Dict]:
        """Import entities without IDs, generating new sequential IDs.
        
        Args:
            entities: List of entity dicts (without 'id' field)
            entity_type: Type of entities being imported
        
        Returns:
            List of entities with generated IDs
        """
        if not entities:
            return []
        
        # Generate IDs
        new_ids = self.id_gen.generate_batch(entity_type, len(entities))
        
        # Add IDs to entities
        result = []
        for entity, new_id in zip(entities, new_ids):
            entity_copy = entity.copy()
            entity_copy['id'] = new_id
            result.append(entity_copy)
        
        logger.info(f"Imported {len(entities)} {entity_type} entities with auto-generated IDs")
        return result


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.DEBUG)
    
    from scheduler_app.config import CONFIG_DIR
    
    # Create ID generator (will initialize id_sequences.json if needed)
    gen = IDGenerator()
    
    print("=== ID Generator Examples ===\n")
    
    # Generate individual IDs
    print("1. Generate individual IDs:")
    for entity_type in ['person', 'service', 'assign']:
        new_id = gen.generate_id(entity_type)
        print(f"  {entity_type}: {new_id}")
    print()
    
    # Generate batch IDs
    print("2. Generate batch IDs:")
    person_ids = gen.generate_batch('person', 3)
    print(f"  Generated 3 person IDs: {person_ids}")
    print()
    
    # Check current sequences
    print("3. Current sequences:")
    sequences = gen.get_all_sequences()
    for entity_type, next_seq in sequences.items():
        print(f"  {entity_type}: {next_seq:06d}")
    print()
    
    # Validate ID format
    print("4. ID format validation:")
    test_ids = ['person_000001', 'person_00001', 'Person_000001', 'person-000001', 'valid_000042']
    for test_id in test_ids:
        is_valid = IDGenerator.validate_id_format(test_id)
        print(f"  {test_id}: {'✓ Valid' if is_valid else '✗ Invalid'}")
    print()
    
    # Extract info from IDs
    print("5. Extract info from IDs:")
    test_id = 'assign_000152'
    entity_type = IDGenerator.extract_entity_type(test_id)
    seq_num = IDGenerator.extract_sequence_number(test_id)
    print(f"  {test_id} → type='{entity_type}', sequence={seq_num}")
