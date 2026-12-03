def record_readings(database, sensor_readings):
    rows = ((reading.probe_id, reading.temperature) for reading in sensor_readings)
    with database:
        database.executemany(
            "INSERT INTO sensor_readings (probe_id, temperature) VALUES (?, ?)",
            rows,
        )
