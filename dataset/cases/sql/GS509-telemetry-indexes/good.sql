CREATE TABLE probes (
    probe_id INTEGER PRIMARY KEY,
    serial_number TEXT NOT NULL,
    station_name TEXT NOT NULL
);

CREATE TABLE sensor_readings (
    reading_id INTEGER PRIMARY KEY,
    probe_serial TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    temperature_deci_c INTEGER NOT NULL
);

CREATE INDEX probes_by_serial ON probes(serial_number);
CREATE INDEX readings_by_probe_time
    ON sensor_readings(probe_serial, captured_at DESC, reading_id DESC);

SELECT readings.reading_id, probes.station_name, readings.temperature_deci_c
FROM sensor_readings AS readings
JOIN probes ON probes.serial_number = readings.probe_serial
WHERE readings.probe_serial = :serial_number
  AND readings.captured_at >= :since_utc
ORDER BY readings.captured_at DESC, readings.reading_id DESC
LIMIT 80;
