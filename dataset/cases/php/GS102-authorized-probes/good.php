<?php

declare(strict_types=1);

function registeredReadings(array $sensorReadings, array $registeredCodes): array
{
    $registeredByCode = array_flip($registeredCodes);
    $selected = [];
    foreach ($sensorReadings as $reading) {
        if (isset($registeredByCode[$reading['sensor_code']])) {
            $selected[] = $reading;
        }
    }

    return $selected;
}
