<?php

declare(strict_types=1);

function dashboardWeather(string $weatherService): array
{
    $url = $weatherService . '/weather/anglet';
    $cacheKey = 'surfrider:weather:' . hash('sha256', $url);
    $cacheEnabled = function_exists('apcu_enabled') && apcu_enabled();
    if ($cacheEnabled) {
        $forecast = apcu_fetch($cacheKey, $found);
        if ($found) {
            return $forecast;
        }
    }

    $body = file_get_contents($url);
    if ($body === false) {
        throw new RuntimeException('Weather service unavailable');
    }

    $forecast = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    if ($cacheEnabled && is_array($forecast)) {
        apcu_add($cacheKey, $forecast, 300);
    }

    return $forecast;
}
