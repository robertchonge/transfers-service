from datetime import datetime, timedelta, timezone

import pytest


def create(client, **overrides):
    body = {"customerId": 1, "recipientId": 1, "amount": 100}
    body.update(overrides)
    return client.post("/transfers", json=body)


def insert_transfer(db, customer_id=1, recipient_id=1, status="PENDING", created_at=None):
    created_at = created_at or datetime.now(timezone.utc)
    return db.execute(
        "INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) "
        "VALUES (%s, %s, 100, 3, 103, %s, %s) RETURNING id",
        (customer_id, recipient_id, status, created_at),
    ).fetchone()[0]


# ---- GET /health ---------------------------------------------------------------------------

def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_error_when_database_is_down(client, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody:nothing@127.0.0.1:1/none")
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] == "error"


# ---- POST /transfers -----------------------------------------------------------------------

def test_create_transfer_calculates_fee_and_total(client):
    response = create(client, amount=100)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "PENDING"
    assert (data["amount"], data["fee"], data["total"]) == ("100.00", "3.00", "103.00")
    assert data["customerId"] == 1 and data["recipientId"] == 1


def test_create_transfer_applies_minimum_fee(client):
    data = create(client, amount=10).json()
    assert (data["fee"], data["total"]) == ("2.00", "12.00")


def test_create_transfer_with_cents(client):
    data = create(client, amount=66.67).json()
    assert (data["fee"], data["total"]) == ("2.00", "68.67")


@pytest.mark.parametrize("amount", [9.99, 0, -5, 1000.01, 5000, "abc", 10.999, None])
def test_invalid_amount_is_rejected_with_400(client, amount):
    response = create(client, amount=amount)
    assert response.status_code == 400
    assert response.json()["detail"]


def test_boundaries_are_accepted(client):
    assert create(client, amount=10).status_code == 201
    assert create(client, amount=1000).status_code == 201


def test_missing_field_is_400(client):
    response = client.post("/transfers", json={"customerId": 1, "amount": 50})
    assert response.status_code == 400
    assert "recipientId" in response.json()["detail"]


def test_unknown_customer_is_400(client):
    response = create(client, customerId=999)
    assert response.status_code == 400
    assert "does not exist" in response.json()["detail"]


def test_recipient_of_another_customer_is_400(client):
    response = create(client, customerId=1, recipientId=3)  # recipient 3 belongs to customer 2
    assert response.status_code == 400
    assert "does not belong" in response.json()["detail"]


# ---- GET /transfers/{id} -------------------------------------------------------------------

def test_get_transfer(client):
    created = create(client).json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_transfer_is_404(client):
    assert client.get("/transfers/12345").status_code == 404


def test_get_transfer_with_bad_id_is_400(client):
    assert client.get("/transfers/abc").status_code == 400


# ---- PATCH /transfers/{id}/cancel ----------------------------------------------------------

def test_cancel_pending_transfer(client):
    transfer_id = create(client).json()["id"]
    response = client.patch(f"/transfers/{transfer_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancelling_twice_gives_409(client):
    transfer_id = create(client).json()["id"]
    client.patch(f"/transfers/{transfer_id}/cancel")
    assert client.patch(f"/transfers/{transfer_id}/cancel").status_code == 409


def test_cannot_cancel_a_paid_transfer(client, db):
    transfer_id = insert_transfer(db, status="PAID")
    response = client.patch(f"/transfers/{transfer_id}/cancel")
    assert response.status_code == 409
    assert "PAID" in response.json()["detail"]


def test_cancel_unknown_transfer_is_404(client):
    assert client.patch("/transfers/12345/cancel").status_code == 404


# ---- GET /customers/{id}/transfers ---------------------------------------------------------

def test_list_is_newest_first_and_only_for_that_customer(client, db):
    now = datetime.now(timezone.utc)
    oldest = insert_transfer(db, created_at=now - timedelta(days=2))
    newest = insert_transfer(db, created_at=now - timedelta(hours=1))
    middle = insert_transfer(db, created_at=now - timedelta(days=1))
    insert_transfer(db, customer_id=2, recipient_id=3)  # belongs to another customer
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == [newest, middle, oldest]


def test_list_can_filter_by_status(client, db):
    pending = insert_transfer(db, status="PENDING")
    insert_transfer(db, status="PAID")
    response = client.get("/customers/1/transfers", params={"status": "PENDING"})
    assert [t["id"] for t in response.json()] == [pending]


def test_list_rejects_unknown_status(client):
    assert client.get("/customers/1/transfers", params={"status": "DONE"}).status_code == 400


def test_list_for_unknown_customer_is_404(client):
    assert client.get("/customers/999/transfers").status_code == 404
