import logging
from pathlib import Path as FilePath
from typing import Iterator, List, Optional

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Path, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from psycopg.rows import dict_row

from . import repository
from .config import get_database_url
from .fees import MAX_AMOUNT, MIN_AMOUNT, calculate_fee
from .schemas import MAX_ID, Status, TransferCreate, TransferOut

log = logging.getLogger("transfers")
WEB_DIR = FilePath(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Wiremit Transfers Service", version="0.1.0")


def get_conn() -> Iterator[psycopg.Connection]:
    """One database connection per request, always closed afterwards."""
    try:
        conn = psycopg.connect(
            get_database_url(), row_factory=dict_row, autocommit=True, connect_timeout=3
        )
    except (RuntimeError, psycopg.Error):
        log.exception("Could not connect to the database")
        raise HTTPException(status_code=503, detail="Database unavailable")
    try:
        yield conn
    finally:
        conn.close()


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc: RequestValidationError):
    """Return 400 with a readable message instead of FastAPI's default 422."""
    problems = [
        f"{'.'.join(str(part) for part in err['loc'][1:])}: {err['msg']}" for err in exc.errors()
    ]
    return JSONResponse(status_code=400, content={"detail": "Invalid request: " + "; ".join(problems)})


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health")
def health():
    try:
        with psycopg.connect(get_database_url(), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except (RuntimeError, psycopg.Error):
        log.exception("Health check failed")
        return JSONResponse(
            status_code=503, content={"status": "error", "detail": "Database unreachable"}
        )
    return {"status": "ok"}


@app.post("/transfers", response_model=TransferOut, status_code=201)
def create_transfer(body: TransferCreate, conn=Depends(get_conn)):
    if not MIN_AMOUNT <= body.amount <= MAX_AMOUNT:
        raise HTTPException(400, f"amount must be between {MIN_AMOUNT} and {MAX_AMOUNT} USD")
    if not repository.customer_exists(conn, body.customer_id):
        raise HTTPException(400, f"Customer {body.customer_id} does not exist")
    if not repository.recipient_belongs_to_customer(conn, body.recipient_id, body.customer_id):
        raise HTTPException(
            400,
            f"Recipient {body.recipient_id} does not exist or does not belong to "
            f"customer {body.customer_id}",
        )
    fee = calculate_fee(body.amount)
    total = body.amount + fee
    return repository.insert_transfer(
        conn, body.customer_id, body.recipient_id, body.amount, fee, total
    )


@app.get("/transfers/{transfer_id}", response_model=TransferOut)
def get_transfer(transfer_id: int = Path(gt=0, le=MAX_ID), conn=Depends(get_conn)):
    row = repository.get_transfer(conn, transfer_id)
    if row is None:
        raise HTTPException(404, f"Transfer {transfer_id} not found")
    return row


@app.patch("/transfers/{transfer_id}/cancel", response_model=TransferOut)
def cancel_transfer(transfer_id: int = Path(gt=0, le=MAX_ID), conn=Depends(get_conn)):
    row, current_status = repository.cancel_pending_transfer(conn, transfer_id)
    if row:
        return row
    if current_status is None:
        raise HTTPException(404, f"Transfer {transfer_id} not found")
    raise HTTPException(
        409,
        f"Transfer {transfer_id} is {current_status}; only PENDING transfers can be cancelled",
    )


@app.get("/customers/{customer_id}/transfers", response_model=List[TransferOut])
def list_customer_transfers(
    customer_id: int = Path(gt=0, le=MAX_ID),
    status: Optional[Status] = Query(default=None),
    conn=Depends(get_conn),
):
    if not repository.customer_exists(conn, customer_id):
        raise HTTPException(404, f"Customer {customer_id} not found")
    return repository.list_customer_transfers(conn, customer_id, status.value if status else None)
