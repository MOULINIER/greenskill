<?php

declare(strict_types=1);

function calibratedTemperatures(array $sensorReadings, string $configPath): array
{
    if ($sensorReadings === []) {
        return [];
    }

    $temperatures = [];
    foreach ($sensorReadings as $reading) {
        $contents = file_get_contents($configPath);
        if ($contents === false) {
            throw new RuntimeException('Calibration file unavailable');
        }
        $calibration = json_decode($contents, true, 512, JSON_THROW_ON_ERROR);
        $offset = $calibration[$reading['sensor_code']] ?? 0;
        $temperatures[] = $reading['temperature_millic'] + $offset;
    }

    return $temperatures;
}
