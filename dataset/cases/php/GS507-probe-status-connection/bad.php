<?php

declare(strict_types=1);

function probeStatus(string $dsn, int $probeId): ?string
{
    $db = new PDO($dsn);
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

    $statuses = [];
    foreach ($probeIds as $probeId) {
        $statuses[$probeId] = probeStatus($dsn, $probeId);
    }

    return $statuses;
}
