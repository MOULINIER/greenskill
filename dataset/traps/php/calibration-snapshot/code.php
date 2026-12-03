<?php

declare(strict_types=1);

function probeVoltages(array $sensorReadings, string $configPath): array
{
    $calibration = json_decode(file_get_contents($configPath), true, 512, JSON_THROW_ON_ERROR);
    $voltages = [];
    foreach ($sensorReadings as $reading) {
        $voltages[] = $reading['millivolts'] + ($calibration[$reading['sensor_code']] ?? 0);
    }

    return $voltages;
}
