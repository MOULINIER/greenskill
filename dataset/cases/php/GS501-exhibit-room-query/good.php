<?php

declare(strict_types=1);

function wingExhibits(PDO $db, int $wingId): array
{
    $catalog = $db->prepare(
        'SELECT e.id, e.title, e.room_id, r.name AS room_name
         FROM exhibits e LEFT JOIN rooms r ON r.id = e.room_id
         WHERE e.wing_id = ? ORDER BY e.id'
    );
    $catalog->execute([$wingId]);

    return $catalog->fetchAll(PDO::FETCH_ASSOC);
}
