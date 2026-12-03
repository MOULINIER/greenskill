import re

GALLERY_TAG = re.compile(r"[A-Z]{3}-[0-9]{4}")


def gallery_tags(labels):
    return [label for label in labels if GALLERY_TAG.fullmatch(label)]
