import logging

logger = logging.getLogger("museum.importer")


def import_exhibits(path, catalogue):
    try:
        catalogue.import_file(path)
    except OSError as error:
        logger.error(f"Cannot import exhibit records from {path}: {error}")
        raise
