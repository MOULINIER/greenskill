<?php

declare(strict_types=1);

function wingExhibits(PDO $db, int $wingId): array
{
    $catalog = $db->prepare('SELECT id, title, room_id FROM exhibits WHERE wing_id = ? ORDER BY id');
    $catalog->execute([$wingId]);
    $exhibits = $catalog->fetchAll(PDO::FETCH_ASSOC);
    $roomName = $db->prepare('SELECT name FROM rooms WHERE id = ?');

    foreach ($exhibits as &$exhibit) {
        $roomName->execute([$exhibit['room_id']]);
        $name = $roomName->fetchColumn();
        $exhibit['room_name'] = $name === false ? null : $name;
        $roomName->closeCursor();
    }
    unset($exhibit);

    return $exhibits;
}
