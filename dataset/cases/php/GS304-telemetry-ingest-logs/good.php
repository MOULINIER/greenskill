<?php

declare(strict_types=1);

function summarizeTelemetry(array $sensorReadings): array
{
    $lastBySensor = [];
    foreach ($sensorReadings as $reading) {
        $lastBySensor[$reading['sensor_code']] = $reading['temperature_millic'];
    }

    if ($sensorReadings !== []) {
        error_log(sprintf('Received %d telemetry readings from %d sensors', count($sensorReadings), count($lastBySensor)));
    }

    return $lastBySensor;
}
