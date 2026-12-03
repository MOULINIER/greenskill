<?php

declare(strict_types=1);

function voltageTotal(array $sensorReadings): int
{
    $samples = count($sensorReadings);
    $total = 0;
    for ($i = 0; $i < $samples; $i++) {
        $total += $sensorReadings[$i]['millivolts'];
    }

    return $total;
}
