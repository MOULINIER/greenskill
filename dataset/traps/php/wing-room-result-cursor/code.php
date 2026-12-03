<?php

declare(strict_types=1);

function roomLabels(PDO $db, int $wingId): array
{
    $query = $db->prepare('SELECT id, name FROM rooms WHERE wing_id = ? ORDER BY id');
    $query->execute([$wingId]);

    $labels = [];
    while ($room = $query->fetch(PDO::FETCH_ASSOC)) {
        $labels[$room['id']] = $room['name'];
    }

    return $labels;
}
