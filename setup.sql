CREATE CATALOG IF NOT EXISTS bronze;
CREATE CATALOG IF NOT EXISTS silver;
CREATE CATALOG IF NOT EXISTS gold;

CREATE SCHEMA IF NOT EXISTS bronze.demo;
CREATE SCHEMA IF NOT EXISTS silver.demo;

CREATE TABLE IF NOT EXISTS bronze.demo.order_events
USING DELTA AS
SELECT * FROM VALUES
    (1001, DATE '2026-12-01', 'placed',    25.00),
    (1002, DATE '2026-12-02', 'placed',    12.50),
    (1002, DATE '2026-12-03', 'shipped',   NULL),
    (1002, DATE '2026-12-03', 'shipped',   NULL),
    (1003, DATE '2026-12-04', 'cancelled',  0.00)
AS events(order_id, event_date, status, amount);
