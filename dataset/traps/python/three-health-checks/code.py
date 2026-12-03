def cockpit_status(client):
    status = {}
    for probe in ("air", "ground", "wind"):
        response = client.get(f"/instrument/{probe}/status", timeout=2)
        response.raise_for_status()
        status[probe] = response.json()
    return status
