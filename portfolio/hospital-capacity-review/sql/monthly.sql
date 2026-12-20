PRAGMA foreign_keys = ON;
CREATE TABLE provider (
    code TEXT PRIMARY KEY NOT NULL,
    name TEXT UNIQUE NOT NULL
);

-- Activity is a monthly flow. The remaining measures are mutually exclusive stocks.
CREATE TABLE measure (label TEXT PRIMARY KEY NOT NULL, lower_day INTEGER UNIQUE);
INSERT INTO measure VALUES
  ('tests', NULL), ('0-7 days', 0), ('8-14 days', 8), ('15-21 days', 15),
  ('22-28 days', 22), ('29-35 days', 29), ('36-42 days', 36), ('43-49 days', 43),
  ('50-56 days', 50), ('57-63 days', 57), ('64-70 days', 64), ('71-77 days', 71),
  ('78-84 days', 78), ('85-91 days', 85), ('92-182 days', 92), ('183-273 days', 183),
  ('274-364 days', 274), ('365 days and over', 365);

CREATE TABLE observation (
    month_end TEXT NOT NULL,
    board TEXT NOT NULL REFERENCES provider(code),
    measure TEXT NOT NULL REFERENCES measure(label),
    n INTEGER NOT NULL CHECK(typeof(n) = 'integer' AND n >= 0),
    PRIMARY KEY (month_end, board, measure)
);

-- Expect all 18 measures even where the reported count is zero.
CREATE VIEW missing AS
WITH RECURSIVE calendar(day) AS (
    VALUES ('2025-11-30')
    UNION ALL
    SELECT date(day, 'start of month', '+2 months', '-1 day')
    FROM calendar WHERE day < '2026-10-31'
)
SELECT day, code, label FROM calendar CROSS JOIN provider CROSS JOIN measure
EXCEPT SELECT month_end, board, measure FROM observation;

-- Reconcile each wait band separately to catch offsetting transcription errors.
CREATE VIEW mismatches AS
SELECT month_end, measure,
       SUM(CASE WHEN board = 'S92000003' THEN -n ELSE n END) AS delta
FROM observation GROUP BY month_end, measure
HAVING delta <> 0;

CREATE VIEW monthly AS
WITH totals AS (
    SELECT month_end, board,
           SUM(CASE WHEN lower_day IS NOT NULL THEN n ELSE 0 END) AS waiting,
           SUM(CASE WHEN lower_day >= 43 THEN n ELSE 0 END) AS over_6w,
           SUM(CASE WHEN lower_day >= 92 THEN n ELSE 0 END) AS over_13w,
           MAX(CASE WHEN measure = 'tests' THEN n END) AS tests
    FROM observation JOIN measure ON measure = label
    WHERE board <> 'S92000003'
    GROUP BY month_end, board
), trailing AS (
    SELECT *,
           LAG(tests, 1) OVER history AS prior,
           LAG(tests, 2) OVER history AS earlier
    FROM totals
    WINDOW history AS (PARTITION BY board ORDER BY month_end)
)
SELECT month_end, board, name, waiting, over_6w, over_13w, tests,
       tests + prior + earlier
         - MIN(tests, prior, earlier) - MAX(tests, prior, earlier) AS median_tests
FROM trailing JOIN provider ON code = board;
