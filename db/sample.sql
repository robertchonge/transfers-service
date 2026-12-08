-- Sample data: 4 customers, 5 recipients, 12 transfers (mixed statuses and dates).
-- Dates are relative to now() so the report queries always have something to show.
-- Fees follow the rule: 3% of the amount, minimum USD 2.00, rounded half up to cents.
-- All names, emails and phone numbers are made up.

INSERT INTO customers (id, full_name, email) VALUES
    (1, 'Tendai Moyo',      'tendai.moyo@example.com'),
    (2, 'Rudo Chikwanha',   'rudo.chikwanha@example.com'),
    (3, 'Farai Ndlovu',     'farai.ndlovu@example.com'),
    (4, 'Chipo Mutasa',     'chipo.mutasa@example.com');   -- never sends a transfer (query c)

INSERT INTO recipients (id, customer_id, full_name, phone) VALUES
    (1, 1, 'Mai Moyo',         '+263 77 000 0001'),
    (2, 1, 'Tafara Moyo',      '+263 77 000 0002'),
    (3, 2, 'Gogo Chikwanha',   '+263 77 000 0003'),
    (4, 3, 'Tinashe Ndlovu',   '+263 77 000 0004'),
    (5, 3, 'Nyasha Ndlovu',    '+263 77 000 0005');

INSERT INTO transfers (id, customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    ( 1, 1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '2 days'),
    ( 2, 1, 2,  250.00,  7.50,  257.50, 'PAID',      now() - interval '1 day'),
    ( 3, 1, 1,   40.00,  2.00,   42.00, 'PENDING',   now() - interval '3 hours'),
    ( 4, 1, 2,   25.00,  2.00,   27.00, 'CANCELLED', now() - interval '30 hours'),
    ( 5, 2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '5 hours'),
    ( 6, 2, 3,   75.50,  2.27,   77.77, 'FAILED',    now() - interval '52 hours'),
    ( 7, 2, 3,   10.00,  2.00,   12.00, 'PENDING',   now() - interval '2 hours'),
    ( 8, 3, 4,  500.00, 15.00,  515.00, 'PAID',      now() - interval '40 days'),
    ( 9, 3, 5,  300.00,  9.00,  309.00, 'PAID',      now() - interval '4 hours'),
    (10, 3, 4,  800.00, 24.00,  824.00, 'PENDING',   now() - interval '20 minutes'),
    (11, 3, 5,  120.00,  3.60,  123.60, 'PAID',      now() - interval '45 days'),
    (12, 1, 1,   60.00,  2.00,   62.00, 'PAID',      now() - interval '70 days');

-- Ids were inserted explicitly, so move the sequences past them for new rows.
SELECT setval(pg_get_serial_sequence('customers',  'id'), (SELECT MAX(id) FROM customers));
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT MAX(id) FROM recipients));
SELECT setval(pg_get_serial_sequence('transfers',  'id'), (SELECT MAX(id) FROM transfers));
