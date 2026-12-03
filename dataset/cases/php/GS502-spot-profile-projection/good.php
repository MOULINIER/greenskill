<?php

declare(strict_types=1);

use SymfonyComponentHttpFoundationJsonResponse;

final class SpotProfileController
{
    public function __construct(private PDO $db)
    {
    }

    public function __invoke(int $spotId): JsonResponse
    {
        $query = $this->db->prepare('SELECT id, name, break_type FROM spots WHERE id = ?');
        $query->execute([$spotId]);
        $spot = $query->fetch(PDO::FETCH_ASSOC);

        if ($spot === false) {
            return new JsonResponse(['message' => 'Spot not found'], 404);
        }

        return new JsonResponse([
            'id' => $spot['id'],
            'name' => $spot['name'],
            'break_type' => $spot['break_type'],
        ]);
    }
}
