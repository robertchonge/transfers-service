import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


@pytest.fixture(scope="session")
def test_db_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set (see README: how to run the tests)")
    # Point the app at the test database for the whole test session.
    os.environ["DATABASE_URL"] = url
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(SCHEMA_FILE.read_text())  # recreates the tables
    return url


@pytest.fixture
def db(test_db_url):
    """A direct connection for arranging test data, with clean tables for every test."""
    with psycopg.connect(test_db_url, autocommit=True) as conn:
        conn.execute("TRUNCATE transfers, recipients, customers RESTART IDENTITY CASCADE")
        conn.execute(
            "INSERT INTO customers (full_name, email) VALUES "
            "('Test Customer One', 'one@example.com'), ('Test Customer Two', 'two@example.com')"
        )
        conn.execute(
            "INSERT INTO recipients (customer_id, full_name) VALUES "
            "(1, 'Recipient A'), (1, 'Recipient B'), (2, 'Recipient C')"
        )
        yield conn


@pytest.fixture
def client(db):
    from app.main import app

    return TestClient(app)
