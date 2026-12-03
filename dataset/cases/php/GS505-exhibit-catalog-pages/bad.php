<?php

declare(strict_types=1);

use App\Models\Exhibit;
use Illuminate\Http\JsonResponse;

function exhibitCatalog(): JsonResponse
{
    $exhibits = Exhibit::query()->orderBy('opened_on')->orderBy('id')->get();

    return response()->json(['data' => $exhibits]);
}
