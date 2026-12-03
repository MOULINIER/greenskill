CREATE TABLE exhibit_draw_slots (
    slot INT PRIMARY KEY,
    exhibit_id BIGINT NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL
);

CREATE TABLE gallery_events (
    event_id BIGINT PRIMARY KEY,
    room_id BIGINT NOT NULL,
    starts_at DATETIME NOT NULL,
    INDEX events_by_room (room_id, starts_at)
);

SELECT exhibit_id, title
FROM exhibit_draw_slots
ORDER BY RAND()
LIMIT 1;

SELECT COUNT(*) > 0 AS has_events
FROM gallery_events
WHERE room_id = @room_id AND starts_at >= @opens_at;
