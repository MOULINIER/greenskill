<?php

declare(strict_types=1);

use App\Models\Exhibit;

function publishedExhibitCount(): int
{
    return Exhibit::query()->where('status', 'published')->count();
}
