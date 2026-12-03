<?php

declare(strict_types=1);

use App\Models\Exhibit;

function publishedExhibitCount(): int
{
    return Exhibit::all()->where('status', 'published')->count();
}
