<?php

declare(strict_types=1);

function exhibitList(array $exhibits): string
{
    $items = [];
    foreach ($exhibits as $exhibit) {
        $title = htmlspecialchars($exhibit['title'], ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
        $items[] = "<li>{$title}</li>";
    }

    return '<ul>' . implode('', $items) . '</ul>';
}
