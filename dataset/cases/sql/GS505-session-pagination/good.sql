SELECT session_id, started_at, spot_id, duration_min
FROM surf_sessions
WHERE surfer_id = :surfer_id
  AND (started_at, session_id) < (:before_started_at, :before_session_id)
ORDER BY started_at DESC, session_id DESC
LIMIT 50;
