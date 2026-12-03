<?php

declare(strict_types=1);

use App\Models\Exhibit;

$exhibits = Exhibit::with('room')->where('featured', true)->orderBy('id')->get();
?>
<ul class="featured-exhibits">
    <?php foreach ($exhibits as $e): ?>
        <li>
            <?= htmlspecialchars($e->title, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>
            <span><?= htmlspecialchars($e->room?->name ?? 'Room pending', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?></span>
        </li>
    <?php endforeach; ?>
</ul>
