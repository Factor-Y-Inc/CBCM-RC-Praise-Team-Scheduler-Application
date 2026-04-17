"""Test configuration and fixtures."""

import pytest
from pathlib import Path
import tempfile
from typing import Generator

@pytest.fixture
def temp_dataset_dir() -> Generator[Path, None, None]:
    """Provide a temporary directory for test datasets."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_people_data():
    """Sample people data for testing."""
    return [
        {
            "person_id": "person_001",
            "display_name": "John Smith",
            "chinese_name": "約翰·史密斯",
            "email": "john@example.com",
            "status": "active",
            "default_team_ids": ["team_worship"],
            "role_eligibility": ["role_worship_lead", "role_singer"],
            "preferred_service_types": ["sunday_am"],
            "notes": "",
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        }
    ]


@pytest.fixture
def sample_roles_data():
    """Sample roles data for testing."""
    return [
        {
            "role_id": "role_worship_lead",
            "role_name": "Worship Lead",
            "role_name_zh": "領詩",
            "category": "leadership",
            "min_people": 1,
            "max_people": 1,
            "column_order": 2,
            "active": True,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        }
    ]
