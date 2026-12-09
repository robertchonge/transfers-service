"""All SQL lives here, so the API code stays easy to read."""
from typing import Optional

COLUMNS = "id, customer_id, recipient_id, amount, fee, total, status, created_at"


def customer_exists(conn, customer_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM customers WHERE id = %s", (customer_id,)).fetchone()
    return row is not None


def recipient_belongs_to_customer(conn, recipient_id: int, customer_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM recipients WHERE id = %s AND customer_id = %s",
        (recipient_id, customer_id),
    ).fetchone()
    return row is not None


def insert_transfer(conn, customer_id, recipient_id, amount, fee, total) -> dict:
    with conn.transaction():
        return conn.execute(
            f"""
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
            RETURNING {COLUMNS}
            """,
            (customer_id, recipient_id, amount, fee, total),
        ).fetchone()


def get_transfer(conn, transfer_id: int) -> Optional[dict]:
    return conn.execute(
        f"SELECT {COLUMNS} FROM transfers WHERE id = %s", (transfer_id,)
    ).fetchone()


def cancel_pending_transfer(conn, transfer_id: int):
    """Cancel a transfer only if it is still PENDING (one atomic UPDATE).

    Returns (row, current_status):
      - (row, None)    the transfer was PENDING and is now CANCELLED
      - (None, status) the transfer exists but is not PENDING
      - (None, None)   the transfer does not exist
    """
    with conn.transaction():
        row = conn.execute(
            f"""
            UPDATE transfers SET status = 'CANCELLED'
            WHERE id = %s AND status = 'PENDING'
            RETURNING {COLUMNS}
            """,
            (transfer_id,),
        ).fetchone()
        if row:
            return row, None
        current = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
        return None, (current["status"] if current else None)


def list_customer_transfers(conn, customer_id: int, status: Optional[str] = None) -> list:
    sql = f"SELECT {COLUMNS} FROM transfers WHERE customer_id = %s"
    params = [customer_id]
    if status:
        sql += " AND status = %s"
        params.append(status)
    sql += " ORDER BY created_at DESC, id DESC"
    return conn.execute(sql, params).fetchall()
