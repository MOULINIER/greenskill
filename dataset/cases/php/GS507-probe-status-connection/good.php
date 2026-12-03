<?php

declare(strict_types=1);

function probeStatus(PDO $db, int $probeId): ?string
{
    $query = $db->prepare('SELECT status FROM probes WHERE id = ?');
    $query->execute([$probeId]);
    $status = $query->fetchColumn();

    return $status === false || $status === null ? null : (string) $status;
}

function cockpitStatuses(string $dsn, array $probeIds): array
{
    if ($probeIds === []) {
        return [];
    }

    $db = new PDO($dsn);
    $statuses = [];
    foreach ($probeIds as $probeId) {
        $statuses[$probeId] = probeStatus($db, $probeId);
    }

    return $statuses;
}
