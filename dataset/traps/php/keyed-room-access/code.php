<?php

declare(strict_types=1);

function visibleExhibits(array $exhibits, array $roomPermissions): array
{
    $visible = [];
    foreach ($exhibits as $exhibit) {
        if (isset($roomPermissions[$exhibit['room_code']])) {
            $visible[] = $exhibit;
        }
    }

    return $visible;
}
