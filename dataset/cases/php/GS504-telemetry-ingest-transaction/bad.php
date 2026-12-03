<?php

declare(strict_types=1);

function storeTelemetry(PDO $db, array $sensorReadings): void
{
    if ($sensorReadings === []) {
        return;
    }

    foreach ($sensorReadings as $reading) {
        $statement = $db->prepare(
            'INSERT INTO sensor_readings (sensor_id, observed_at, temperature_millic) VALUES (?, ?, ?)'
        );
        $statement->execute([$reading['sensor_id'], $reading['observed_at'], $reading['temperature_millic']]);
    }
}
