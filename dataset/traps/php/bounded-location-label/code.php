<?php

declare(strict_types=1);

function routeLabel(string $countryCode, string $regionCode, string $sectorCode): string
{
    $route = '';
    foreach ([$countryCode, $regionCode, $sectorCode] as $segment) {
        if ($segment !== '') {
            $route .= '/' . $segment;
        }
    }

    return $route;
}
