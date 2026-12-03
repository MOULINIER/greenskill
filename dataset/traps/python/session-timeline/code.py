from operator import attrgetter


def chronological_sessions(surf_sessions):
    return sorted(surf_sessions, key=attrgetter("started_at", "session_id"))
