SELECT spot_id, COUNT(*) AS session_count
FROM surf_sessions
WHERE started_at >= :month_start AND started_at < :next_month_start
GROUP BY spot_id;
