<?php

declare(strict_types=1);

function storeTelemetry(PDO $db, array $sensorReadings): void
{
    if ($sensorReadings === []) {
        return;
    }

    $statement = $db->prepare(
        'INSERT INTO sensor_readings (sensor_id, observed_at, temperature_millic) VALUES (?, ?, ?)'
    );
    $db->beginTransaction();

    try {
        foreach ($sensorReadings as $reading) {
            $statement->execute([$reading['sensor_id'], $reading['observed_at'], $reading['temperature_millic']]);
        }
        $db->commit();
    } catch (Throwable $failure) {
        if ($db->inTransaction()) {
            $db->rollBack();
        }
        throw $failure;
    }
}
