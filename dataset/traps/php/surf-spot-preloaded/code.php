<?php

declare(strict_types=1);

use App\Models\Session;

function recentSpotNames(int $surferId): array
{
    $surfSessions = Session::with('spot')->where('surfer_id', $surferId)->latest()->limit(20)->get();
    $names = [];
    foreach ($surfSessions as $session) {
        $names[] = $session->spot?->name;
    }

    return $names;
}
