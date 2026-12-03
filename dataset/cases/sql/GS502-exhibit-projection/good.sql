SELECT exhibit_id, title, opened_on
FROM exhibits
WHERE room_id = :room_id
ORDER BY opened_on, exhibit_id
LIMIT 30;
