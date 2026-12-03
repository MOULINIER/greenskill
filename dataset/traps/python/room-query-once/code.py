def append_room_options(database, building_id, form):
    rooms = database.execute(
        "SELECT room_id, name FROM rooms WHERE building_id = ? ORDER BY name LIMIT 50",
        (building_id,),
    )
    for room_id, name in rooms:
        form.add_option(room_id, name)
