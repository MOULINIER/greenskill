CREATE TABLE spot_flags (
    spot_id INTEGER PRIMARY KEY,
    closure_reason TEXT NOT NULL
);

SELECT EXISTS (
    SELECT *
    FROM spot_flags
    WHERE spot_id = :spot_id
) AS is_closed;
