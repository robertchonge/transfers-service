# Wiremit Transfers Service (Graduate Trainee practical)

A first version of a transfers service: customers send USD to saved recipients.
Fee: 3% of the amount, minimum USD 2.00. The customer pays amount plus fee. Amounts must be USD 10 to 1,000.

**Stack:** Python 3.12, FastAPI, PostgreSQL 16, psycopg 3, pytest, Docker, GitHub Actions.

## Where I focused and why

I focused on **backend and data**: a strict schema (constraints enforce the business rules even if the API is bypassed), exact money handling with `Decimal` and `NUMERIC`, validated endpoints and tests. I then added **Docker and CI** so it runs anywhere, and a **small web page** to try the API. These are the areas I am strongest in, and they matter most when the service moves real money.

## Run it (one command)

Requires Docker with Compose.

```bash
cp .env.example .env        # then choose a password inside .env
docker compose up --build
```

- API and demo page: http://localhost:8000 (interactive docs at http://localhost:8000/docs)
- The database starts first, loads `db/schema.sql` and `db/sample_data.sql`, and then the API starts.
- To reset the data: `docker compose down -v` and run `up` again (the schema loads only on a fresh volume).

Quick check:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/transfers -H "Content-Type: application/json" \
     -d '{"customerId": 1, "recipientId": 1, "amount": 100}'
curl "http://localhost:8000/customers/1/transfers?status=PENDING"
curl -X PATCH http://localhost:8000/transfers/3/cancel
```

## Run the tests

With the stack running:

```bash
docker compose exec api pytest -q
```

The tests use a separate `wiremit_test` database (created automatically), so they never touch the sample data.
The fee tests need no database. GitHub Actions runs the whole suite on every push (`.github/workflows/ci.yml`).

Without Docker for the API: install `requirements-dev.txt`, start any PostgreSQL, create a `wiremit_test` database and set
`TEST_DATABASE_URL`, then run `pytest -q`.

## Database (Task 1)

- `db/schema.sql`: `customers`, `recipients`, `transfers`. Key rules in the database itself:
  - status is limited to `PENDING`, `PAID`, `FAILED`, `CANCELLED`;
  - amount is 10 to 1,000, fee is at least 2.00, and `total = amount + fee`;
  - a composite foreign key makes it impossible to save a transfer to a recipient that belongs to a different customer;
  - money is `NUMERIC(12,2)`, never float; ids are identity columns; indexes support the list and report queries.
- `db/sample_data.sql`: 4 customers, 5 recipients, 12 transfers with mixed statuses and dates (dates are relative to `now()`).
- `db/queries.sql`: (a) PENDING transfers older than one hour, (b) monthly totals per customer, (c) customers with no transfers.
  Run one with: `docker compose exec db psql -U wiremit -d wiremit -f /dev/stdin < db/queries.sql`
  (or paste into any SQL client).

## The fee bug (Task 2)

The original function had these problems, all fixed in `app/fees.py`:

1. `amount * 0.3` charged 30%, not 3%.
2. `fee == 2` compares instead of assigning, so the minimum fee never applied.
3. `round(fee)` rounded to whole dollars and dropped the cents.
4. Python's `round` uses banker's rounding; money should round half up.
5. Floats cannot represent most decimal amounts exactly; `Decimal` is exact.
6. There was no input validation (negative, text, NaN and so on).

## API (Task 3)

| Endpoint | Behaviour |
| --- | --- |
| `GET /health` | `{"status": "ok"}`, or 503 if the database cannot be reached |
| `POST /transfers` | Body `customerId`, `recipientId`, `amount`. Returns 201 with the saved PENDING transfer, or 400 with a clear message |
| `GET /transfers/{id}` | The transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer; 409 if it is not PENDING; 404 if unknown |
| `GET /customers/{id}/transfers` | Newest first; optional `?status=`; 404 for an unknown customer |

## Assumptions

- Invalid input returns **400** (not FastAPI's default 422). An unknown customer, or a recipient that does not belong to the customer, also returns 400 because the brief calls that "invalid input".
- Amounts may have at most two decimal places. Money is returned in JSON as **decimal strings** (for example `"103.00"`) so no precision is lost.
- Cancelling uses a single atomic `UPDATE ... WHERE status = 'PENDING'`, so two simultaneous cancels cannot both succeed.
- Query (b) counts only `PAID` transfers, because fees are not earned on PENDING, FAILED or CANCELLED ones. The comment in `queries.sql` shows how to count everything.
- The demo data uses relative dates; early on the first day of a month, query (b) may show fewer rows.

## What I would do next

- Use a connection pool, and add database migrations (for example Alembic) instead of re-running `schema.sql`.
- Add authentication and idempotency keys on `POST /transfers` so a retry cannot create a duplicate transfer.
- Add pagination to the list endpoint, structured logging and request ids.
- Move PENDING transfers to PAID or FAILED through a payment-provider integration, with an audit log of status changes.

## Not finished

Nothing from the brief is missing. The web page is deliberately minimal.
