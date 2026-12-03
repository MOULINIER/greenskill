<?php

declare(strict_types=1);

use App\Models\Session;

function sessionSpotLabels(): array
{
    $surfSessions = Session::with('spot')->get();
    $labels = [];

    foreach ($surfSessions as $s) {
        $labels[$s->id] = $s->spot?->name;
    }

    ksort($labels);

    return $labels;
}
