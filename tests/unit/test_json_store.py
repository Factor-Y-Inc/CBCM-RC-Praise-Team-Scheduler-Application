"""Unit tests for JSON data storage."""

import pytest
import json
from pathlib import Path
from datetime import datetime
from scheduler_app.storage.json_store import (
    JSONDataStore, NotFoundException, IntegrityError, FileOperationError
)


@pytest.fixture
def temp_dataset_dir(tmp_path):
    """Provide a temporary dataset directory."""
    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    return dataset_dir


@pytest.fixture
def store(temp_dataset_dir):
    """Provide a JSONDataStore with temp directory."""
    return JSONDataStore(dataset_dir=temp_dataset_dir)


class TestCRUDOperations:
    """Test CRUD operations."""
    
    def test_create_entity(self, store):
        """Test creating a new entity."""
        entity = {'id': 'person_000001', 'name': 'Alice', 'email': 'alice@example.com'}
        
        result = store.create('people', entity)
        
        assert result['id'] == 'person_000001'
        assert result['name'] == 'Alice'
        assert 'created_at' in result
        assert 'updated_at' in result
    
    def test_create_without_id_fails(self, store):
        """Test that creating without ID raises error."""
        entity = {'name': 'Alice'}  # Missing 'id'
        
        with pytest.raises(IntegrityError):
            store.create('people', entity)
    
    def test_create_duplicate_id_fails(self, store):
        """Test that duplicate ID raises error."""
        entity1 = {'id': 'person_000001', 'name': 'Alice'}
        entity2 = {'id': 'person_000001', 'name': 'Bob'}
        
        store.create('people', entity1)
        
        with pytest.raises(IntegrityError):
            store.create('people', entity2)
    
    def test_get_by_id(self, store):
        """Test retrieving entity by ID."""
        entity = {'id': 'person_000001', 'name': 'Alice'}
        store.create('people', entity)
        
        result = store.get_by_id('people', 'person_000001')
        
        assert result['name'] == 'Alice'
    
    def test_get_by_id_not_found(self, store):
        """Test that missing ID raises NotFoundException."""
        with pytest.raises(NotFoundException):
            store.get_by_id('people', 'person_000999')
    
    def test_get_all(self, store):
        """Test getting all entities."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        store.create('people', {'id': 'person_000002', 'name': 'Bob'})
        
        results = store.get_all('people')
        
        assert len(results) == 2
        assert results[0]['name'] == 'Alice'
        assert results[1]['name'] == 'Bob'
    
    def test_update_entity(self, store):
        """Test updating entity fields."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice', 'email': 'alice@example.com'})
        
        updated = store.update('people', 'person_000001', {'email': 'alice.new@example.com'})
        
        assert updated['email'] == 'alice.new@example.com'
        assert updated['name'] == 'Alice'  # Unchanged
        assert updated['updated_at'] > updated['created_at']
    
    def test_update_nonexistent_fails(self, store):
        """Test that updating nonexistent entity fails."""
        with pytest.raises(NotFoundException):
            store.update('people', 'person_999', {'name': 'Bob'})
    
    def test_cannot_modify_id(self, store):
        """Test that ID cannot be modified."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        with pytest.raises(IntegrityError):
            store.update('people', 'person_000001', {'id': 'person_000002'})
    
    def test_cannot_modify_created_at(self, store):
        """Test that created_at cannot be modified."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        with pytest.raises(IntegrityError):
            store.update('people', 'person_000001', {'created_at': '2000-01-01T00:00:00'})
    
    def test_delete_entity(self, store):
        """Test hard deleting entity."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        store.delete('people', 'person_000001', soft=False)
        
        with pytest.raises(NotFoundException):
            store.get_by_id('people', 'person_000001')
    
    def test_soft_delete_entity(self, store):
        """Test soft deleting entity."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        store.delete('people', 'person_000001', soft=True)
        
        # Entity still exists but marked deleted
        entity = store.get_by_id('people', 'person_000001')
        assert 'deleted_at' in entity
    
    def test_delete_nonexistent_fails(self, store):
        """Test that deleting nonexistent entity fails."""
        with pytest.raises(NotFoundException):
            store.delete('people', 'person_999')


class TestFiltering:
    """Test entity filtering."""
    
    def test_get_by_field(self, store):
        """Test filtering by single field."""
        store.create('people', {'id': 'person_000001', 'name': 'Alice', 'status': 'active'})
        store.create('people', {'id': 'person_000002', 'name': 'Bob', 'status': 'inactive'})
        store.create('people', {'id': 'person_000003', 'name': 'Charlie', 'status': 'active'})
        
        active = store.get_by_field('people', 'status', 'active')
        
        assert len(active) == 2
        assert all(p['status'] == 'active' for p in active)
    
    def test_get_by_fields(self, store):
        """Test filtering by multiple fields."""
        store.create('assignments', {
            'id': 'assign_000001',
            'person_id': 'person_000001',
            'service_id': 'service_000001',
            'quarter_key': 'Q2-2026'
        })
        store.create('assignments', {
            'id': 'assign_000002',
            'person_id': 'person_000002',
            'service_id': 'service_000001',
            'quarter_key': 'Q2-2026'
        })
        store.create('assignments', {
            'id': 'assign_000003',
            'person_id': 'person_000001',
            'service_id': 'service_000002',
            'quarter_key': 'Q2-2026'
        })
        
        results = store.get_by_fields('assignments', {
            'person_id': 'person_000001',
            'quarter_key': 'Q2-2026'
        })
        
        assert len(results) == 2
        assert all(a['person_id'] == 'person_000001' for a in results)


class TestBulkOperations:
    """Test bulk operations."""
    
    def test_create_many(self, store):
        """Test creating multiple entities."""
        entities = [
            {'id': 'person_000001', 'name': 'Alice'},
            {'id': 'person_000002', 'name': 'Bob'},
            {'id': 'person_000003', 'name': 'Charlie'},
        ]
        
        result = store.create_many('people', entities)
        
        assert len(result) == 3
        assert all('created_at' in e for e in result)
        
        # Verify all created
        all_people = store.get_all('people')
        assert len(all_people) == 3
    
    def test_create_many_empty(self, store):
        """Test creating empty list."""
        result = store.create_many('people', [])
        assert result == []
    
    def test_create_many_duplicate_id_fails(self, store):
        """Test that duplicate IDs in batch fail."""
        entities = [
            {'id': 'person_000001', 'name': 'Alice'},
            {'id': 'person_000001', 'name': 'Bob'},  # Duplicate!
        ]
        
        with pytest.raises(IntegrityError):
            store.create_many('people', entities)
    
    def test_update_many(self, store):
        """Test updating multiple entities."""
        store.create_many('people', [
            {'id': 'person_000001', 'name': 'Alice', 'status': 'active'},
            {'id': 'person_000002', 'name': 'Bob', 'status': 'active'},
        ])
        
        updates = [
            {'id': 'person_000001', 'status': 'inactive'},
            {'id': 'person_000002', 'status': 'inactive'},
        ]
        
        result = store.update_many('people', updates)
        
        assert len(result) == 2
        assert all(p['status'] == 'inactive' for p in result)
    
    def test_delete_many(self, store):
        """Test deleting multiple entities."""
        store.create_many('people', [
            {'id': 'person_000001', 'name': 'Alice'},
            {'id': 'person_000002', 'name': 'Bob'},
            {'id': 'person_000003', 'name': 'Charlie'},
        ])
        
        store.delete_many('people', ['person_000001', 'person_000002'], soft=False)
        
        remaining = store.get_all('people')
        assert len(remaining) == 1
        assert remaining[0]['id'] == 'person_000003'


class TestSpecializedQueries:
    """Test specialized query methods."""
    
    def test_get_assignments_for_service(self, store):
        """Test getting assignments for a service."""
        store.create_many('assignments', [
            {'id': 'assign_000001', 'service_id': 'service_000001', 'person_id': 'person_000001'},
            {'id': 'assign_000002', 'service_id': 'service_000001', 'person_id': 'person_000002'},
            {'id': 'assign_000003', 'service_id': 'service_000002', 'person_id': 'person_000001'},
        ])
        
        assignments = store.get_assignments_for_service('service_000001')
        
        assert len(assignments) == 2
        assert all(a['service_id'] == 'service_000001' for a in assignments)
    
    def test_get_services_for_quarter(self, store):
        """Test getting services in a quarter."""
        store.create_many('services', [
            {'id': 'service_000001', 'quarter_key': 'Q2-2026'},
            {'id': 'service_000002', 'quarter_key': 'Q2-2026'},
            {'id': 'service_000003', 'quarter_key': 'Q3-2026'},
        ])
        
        services = store.get_services_for_quarter('Q2-2026')
        
        assert len(services) == 2
        assert all(s['quarter_key'] == 'Q2-2026' for s in services)


class TestPersistence:
    """Test data persistence to disk."""
    
    def test_data_persists_across_instances(self, temp_dataset_dir):
        """Test that data persists when store instance is recreated."""
        # Create first instance and add data
        store1 = JSONDataStore(dataset_dir=temp_dataset_dir)
        store1.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        # Create second instance
        store2 = JSONDataStore(dataset_dir=temp_dataset_dir)
        
        # Verify data exists
        entity = store2.get_by_id('people', 'person_000001')
        assert entity['name'] == 'Alice'
    
    def test_file_is_json(self, temp_dataset_dir):
        """Test that data is stored as valid JSON."""
        store = JSONDataStore(dataset_dir=temp_dataset_dir)
        store.create('people', {'id': 'person_000001', 'name': 'Alice'})
        
        # Read JSON file directly
        file_path = temp_dataset_dir / 'people.json'
        data = json.loads(file_path.read_text())
        
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]['id'] == 'person_000001'
