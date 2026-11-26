"""Shared test set-up: lets the tests import the app's files."""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import Database  # noqa: E402
from manager import FreelanceRepository  # noqa: E402

TODAY = date(2026, 11, 26)


@pytest.fixture
def repo():
    """A repository on a fresh, empty database in memory."""
    database = Database(":memory:")
    yield FreelanceRepository(database)
    database.close()


@pytest.fixture
def client_id(repo):
    """One client called Rock Café."""
    return repo.add_client("Rock Café", "Daniel", "hello@rockcafe.example")
