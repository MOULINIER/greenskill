def active_readings(sensor_readings, enabled_probes):
    enabled = set(enabled_probes)
    return [reading for reading in sensor_readings if reading.probe_id in enabled]
