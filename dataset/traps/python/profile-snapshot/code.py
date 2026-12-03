from copy import deepcopy


def open_calibration_editor(profile, editor):
    draft = deepcopy(profile)
    editor.load(draft)
    return draft
