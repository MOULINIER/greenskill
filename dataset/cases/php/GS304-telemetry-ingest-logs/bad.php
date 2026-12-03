<?php

declare(strict_types=1);

function summarizeTelemetry(array $sensorReadings): array
{
    $lastBySensor = [];
    foreach ($sensorReadings as $reading) {
        error_log(sprintf('Received telemetry from %s', $reading['sensor_code']));
        $lastBySensor[$reading['sensor_code']] = $reading['temperature_millic'];
    }

    return $lastBySensor;
}
