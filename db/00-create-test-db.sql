-- Runs once when the database volume is first created (docker compose).
-- A separate database keeps the automated tests away from the sample data.
CREATE DATABASE wiremit_test;
