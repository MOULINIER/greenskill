CREATE TABLE sensor_readings (
    reading_id BIGINT PRIMARY KEY,
    probe_id INT NOT NULL,
    captured_at DATETIME NOT NULL,
    temperature_deci_c INT NOT NULL,
    INDEX readings_by_capture (captured_at, reading_id)
);

SELECT reading_id, probe_id, captured_at, temperature_deci_c
FROM sensor_readings
WHERE captured_at >= '2046-01-01'
  AND captured_at < '2047-01-01'
ORDER BY captured_at, reading_id
LIMIT 100;
