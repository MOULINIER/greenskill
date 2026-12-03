<?php

declare(strict_types=1);

function heatAlertCount(array $items, int $thresholdMilliC): int
{
    $alerts = 0;
    $readingCount = count($items);
    for ($i = 0; $i < $readingCount; $i++) {
        if ($items[$i]['temperature_millic'] >= $thresholdMilliC) {
            $alerts++;
        }
    }

    return $alerts;
}
