<?php

declare(strict_types=1);

function dashboardWeather(string $weatherService): array
{
    $url = $weatherService . '/weather/anglet';
    $body = file_get_contents($url);
    if ($body === false) {
        throw new RuntimeException('Weather service unavailable');
    }

    return json_decode($body, true, 512, JSON_THROW_ON_ERROR);
}
