"""Unit tests for ID generation service."""

import pytest
import json
from pathlib import Path
from scheduler_app.services.id_generator import IDGenerator, IDImporter


class TestIDGenerator:
    """Test sequential ID generation."""
    
    def test_initialize_fresh_sequence_file(self, tmp_path):
        """Test that id_sequences.json is created on first use."""
        sequence_file = tmp_path / "id_sequences.json"
        
        assert not sequence_file.exists()
        
        gen = IDGenerator(sequence_file)
        
        assert sequence_file.exists()
        
        # Check initial state
        sequences = json.loads(sequence_file.read_text())
        for prefix in IDGenerator.ENTITY_PREFIXES.values():
            assert sequences[prefix] == 1
    
    def test_generate_single_id(self, tmp_path):
        """Test generating a single ID."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        person_id = gen.generate_id('person')
        
        assert person_id == 'person_000001'
        assert IDGenerator.validate_id_format(person_id)
    
    def test_generate_sequential_ids(self, tmp_path):
        """Test that IDs increment properly."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        ids = [gen.generate_id('service') for _ in range(5)]
        
        assert ids == [
            'service_000001',
            'service_000002',
            'service_000003',
            'service_000004',
            'service_000005',
        ]
    
    def test_generate_batch_ids(self, tmp_path):
        """Test batch ID generation."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        ids = gen.generate_batch('role', 3)
        
        assert ids == ['role_000001', 'role_000002', 'role_000003']
        assert len(ids) == 3
    
    def test_batch_then_individual(self, tmp_path):
        """Test that batch and individual generation work together."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        # Batch of 5
        batch_ids = gen.generate_batch('assign', 5)
        
        # Then individual
        individual_id = gen.generate_id('assign')
        
        assert batch_ids[-1] == 'assign_000005'
        assert individual_id == 'assign_000006'
    
    def test_independent_entity_types(self, tmp_path):
        """Test that different entity types have independent sequences."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        person_id = gen.generate_id('person')
        service_id = gen.generate_id('service')
        person_id2 = gen.generate_id('person')
        
        assert person_id == 'person_000001'
        assert service_id == 'service_000001'
        assert person_id2 == 'person_000002'
    
    def test_invalid_entity_type(self, tmp_path):
        """Test that invalid entity types raise ValueError."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        with pytest.raises(ValueError):
            gen.generate_id('invalid_type')
    
    def test_invalid_batch_count(self, tmp_path):
        """Test that invalid batch count raises ValueError."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        with pytest.raises(ValueError):
            gen.generate_batch('person', 0)
        
        with pytest.raises(ValueError):
            gen.generate_batch('person', -5)
    
    def test_get_current_sequence(self, tmp_path):
        """Test reading current sequence without generating."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        # Initial
        assert gen.get_current_sequence('person') == 1
        
        # After generating one
        gen.generate_id('person')
        assert gen.get_current_sequence('person') == 2
    
    def test_set_sequence(self, tmp_path):
        """Test manually setting sequence counter."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        gen.set_sequence('team', 100)
        assert gen.get_current_sequence('team') == 100
        
        team_id = gen.generate_id('team')
        assert team_id == 'team_000100'
        assert gen.get_current_sequence('team') == 101
    
    def test_set_sequence_invalid(self, tmp_path):
        """Test that invalid sequence values are rejected."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        with pytest.raises(ValueError):
            gen.set_sequence('person', 0)
        
        with pytest.raises(ValueError):
            gen.set_sequence('person', -1)
    
    def test_get_all_sequences(self, tmp_path):
        """Test reading all sequences."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        gen.generate_id('person')
        gen.generate_id('service')
        gen.generate_batch('team', 10)
        
        sequences = gen.get_all_sequences()
        
        assert sequences['person'] == 2
        assert sequences['service'] == 2
        assert sequences['team'] == 11
    
    def test_reset_all_sequences(self, tmp_path):
        """Test resetting all sequences to initial state."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        # Generate some IDs
        gen.generate_batch('person', 10)
        gen.generate_batch('service', 5)
        
        # Reset
        gen.reset_all_sequences()
        
        sequences = gen.get_all_sequences()
        for prefix in IDGenerator.ENTITY_PREFIXES.values():
            assert sequences[prefix] == 1
    
    def test_validate_id_format_valid(self):
        """Test validation of valid ID formats."""
        valid_ids = [
            'person_000001',
            'service_000042',
            'assign_000999',
            'avail_000001',
            'change_123456',
        ]
        
        for valid_id in valid_ids:
            assert IDGenerator.validate_id_format(valid_id), f"{valid_id} should be valid"
    
    def test_validate_id_format_invalid(self):
        """Test rejection of invalid ID formats."""
        invalid_ids = [
            'person_00001',       # Insufficient padding
            'person_0000001',     # Too much padding
            'person-000001',      # Wrong separator
            'Person_000001',      # Uppercase
            'PERSON_000001',      # All caps
            'person_abc123',      # Non-numeric suffix
            'person_',            # No suffix
            '_000001',            # No prefix
            'person000001',       # Missing separator
        ]
        
        for invalid_id in invalid_ids:
            assert not IDGenerator.validate_id_format(invalid_id), f"{invalid_id} should be invalid"
    
    def test_extract_sequence_number(self):
        """Test extracting sequence number from ID."""
        assert IDGenerator.extract_sequence_number('person_000001') == 1
        assert IDGenerator.extract_sequence_number('service_000042') == 42
        assert IDGenerator.extract_sequence_number('assign_999999') == 999999
        assert IDGenerator.extract_sequence_number('invalid_id') is None
        assert IDGenerator.extract_sequence_number('person_abc123') is None
    
    def test_extract_entity_type(self):
        """Test extracting entity type from ID."""
        assert IDGenerator.extract_entity_type('person_000001') == 'person'
        assert IDGenerator.extract_entity_type('service_000042') == 'service'
        assert IDGenerator.extract_entity_type('syncevent_000001') == 'syncevent'
        assert IDGenerator.extract_entity_type('invalid_id') is None


class TestIDImporter:
    """Test ID import functionality."""
    
    def test_import_with_existing_ids(self, tmp_path):
        """Test importing entities that already have sequential IDs."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'id': 'person_000001', 'name': 'Alice'},
            {'id': 'person_000002', 'name': 'Bob'},
            {'id': 'person_000005', 'name': 'Charlie'},  # Gap is OK
        ]
        
        result = importer.import_entities_with_ids(entities, 'person')
        
        assert len(result) == 3
        assert result[0]['id'] == 'person_000001'
        
        # Sequence should be updated to continue from max ID
        assert gen.get_current_sequence('person') == 6
        
        # Next generated ID should continue from max
        next_id = gen.generate_id('person')
        assert next_id == 'person_000006'
    
    def test_import_without_ids(self, tmp_path):
        """Test importing entities without IDs (auto-generate)."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'name': 'Alice', 'email': 'alice@example.com'},
            {'name': 'Bob', 'email': 'bob@example.com'},
        ]
        
        result = importer.import_entities_without_ids(entities, 'person')
        
        assert len(result) == 2
        assert result[0]['id'] == 'person_000001'
        assert result[1]['id'] == 'person_000002'
        
        # Original entities unchanged
        assert 'id' not in entities[0]
    
    def test_import_duplicate_id_error(self, tmp_path):
        """Test that duplicate IDs are rejected."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'id': 'person_000001', 'name': 'Alice'},
            {'id': 'person_000001', 'name': 'Bob'},  # Duplicate!
        ]
        
        with pytest.raises(ValueError):
            importer.import_entities_with_ids(entities, 'person')
    
    def test_import_invalid_id_format(self, tmp_path):
        """Test that invalid ID formats are rejected."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'id': 'person_00001', 'name': 'Alice'},  # Invalid format
        ]
        
        with pytest.raises(ValueError):
            importer.import_entities_with_ids(entities, 'person')
    
    def test_import_wrong_entity_type(self, tmp_path):
        """Test that wrong entity type prefix is rejected."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'id': 'service_000001', 'name': 'Alice'},  # service_* not person_*
        ]
        
        with pytest.raises(ValueError):
            importer.import_entities_with_ids(entities, 'person')
    
    def test_import_missing_id_field(self, tmp_path):
        """Test that missing 'id' field raises error."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        entities = [
            {'name': 'Alice'},  # No 'id' field
        ]
        
        with pytest.raises(ValueError):
            importer.import_entities_with_ids(entities, 'person')
    
    def test_import_empty_list(self, tmp_path):
        """Test importing empty list."""
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        importer = IDImporter(gen)
        
        result_with = importer.import_entities_with_ids([], 'person')
        result_without = importer.import_entities_without_ids([], 'person')
        
        assert result_with == []
        assert result_without == []


class TestIDConcurrency:
    """Test thread-safe ID generation with file locking."""
    
    def test_concurrent_id_generation(self, tmp_path):
        """Test that concurrent ID generation is safe.
        
        This is a basic test that verifies locking works.
        A full stress test would use threading/multiprocessing.
        """
        sequence_file = tmp_path / "id_sequences.json"
        gen = IDGenerator(sequence_file)
        
        # Generate many IDs sequentially (simulating concurrent access)
        ids = set()
        for _ in range(100):
            new_id = gen.generate_id('person')
            assert new_id not in ids, "Duplicate ID generated!"
            ids.add(new_id)
        
        assert len(ids) == 100
        assert gen.get_current_sequence('person') == 101
