<?php

declare(strict_types=1);

function readForecasts(array $spotCodes, string $forecastService): array
{
    $forecasts = [];
    foreach ($spotCodes as $code) {
        $body = file_get_contents($forecastService . '/forecasts/' . rawurlencode($code));
        if ($body === false) {
            throw new RuntimeException('Forecast service unavailable');
        }
        $forecasts[$code] = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    }

    return $forecasts;
}
