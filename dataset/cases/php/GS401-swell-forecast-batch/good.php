<?php

declare(strict_types=1);

function readForecasts(array $spotCodes, string $forecastService): array
{
    if ($spotCodes === []) {
        return [];
    }

    $context = stream_context_create(['http' => [
        'method' => 'POST',
        'header' => "Content-Type: application/json\r\n",
        'content' => json_encode(['spots' => array_values(array_unique($spotCodes))], JSON_THROW_ON_ERROR),
        'timeout' => 5,
    ]]);
    $body = file_get_contents($forecastService . '/forecasts/batch', false, $context);
    if ($body === false) {
        throw new RuntimeException('Forecast service unavailable');
    }

    $forecastsByCode = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    $forecasts = [];
    foreach ($spotCodes as $code) {
        if (!array_key_exists($code, $forecastsByCode)) {
            throw new RuntimeException('Forecast missing for spot ' . $code);
        }
        $forecasts[$code] = $forecastsByCode[$code];
    }

    return $forecasts;
}
