"""
Pytest configuration and fixtures for testing.
"""

import os
import pytest
from unittest.mock import AsyncMock, MagicMock

# Set test environment
os.environ["ENVIRONMENT"] = "testing"
os.environ["JWT_SECRET"] = "test-secret-key"
os.environ["DEBUG"] = "true"


@pytest.fixture
def mock_supabase():
    """Mock Supabase client."""
    mock = MagicMock()
    mock.table.return_value.insert.return_value.execute.return_value.data = [{"id": "test-id"}]
    mock.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    return mock


@pytest.fixture
def mock_pinecone():
    """Mock Pinecone client."""
    mock = MagicMock()
    mock.query.return_value.matches = []
    return mock


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "id": "user-123",
        "email": "test@example.com",
        "full_name": "Test User",
        "role": "user",
        "is_active": True,
        "password_hash": "$2b$12$test_hash"
    }


@pytest.fixture
def sample_document_data():
    """Sample document data for testing."""
    return {
        "id": "doc-123",
        "name": "test_report.pdf",
        "document_type": "report",
        "user_id": "user-123",
        "file_path": "/storage/test_report.pdf",
        "file_size": 1024,
        "mime_type": "application/pdf",
        "status": "indexed",
        "chunk_count": 5
    }


@pytest.fixture
def sample_legal_text():
    """Sample document text for testing chunking."""
    return """
    Section 1 - DEFINITIONS

    1.1 "Agreement" means this Master Services Agreement.

    1.2 "Client" means ABC Corporation, a Delaware corporation.

    1.3 "Effective Date" means January 1, 2024.

    Section 2 - SERVICES

    2.1 Provider agrees to provide the following services to Client:

    (a) Consulting services;
    (b) Document review and analysis;
    (c) Support as needed.

    2.2 The Services shall be performed in accordance with applicable professional standards.

    Section 3 - COMPENSATION

    3.1 Client shall pay Provider a monthly retainer of $10,000.

    3.2 Additional services beyond the scope shall be billed at $500 per hour.
    """
