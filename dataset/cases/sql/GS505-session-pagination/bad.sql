SELECT session_id, started_at, spot_id, duration_min
FROM surf_sessions
WHERE surfer_id = :surfer_id
ORDER BY started_at DESC, session_id DESC;
