<?php

declare(strict_types=1);

function registeredReadings(array $sensorReadings, array $registeredCodes): array
{
    $selected = [];
    foreach ($sensorReadings as $reading) {
        if (in_array($reading['sensor_code'], $registeredCodes, true)) {
            $selected[] = $reading;
        }
    }

    return $selected;
}
