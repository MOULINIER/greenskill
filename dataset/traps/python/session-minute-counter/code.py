def total_minutes(surf_sessions):
    minutes = 0
    for session in surf_sessions:
        minutes += session.duration_min
    return minutes
