"""Audio holotapes from the holotapes/ folder (shown and played on INV > MISC, see misc.py).

Each sub-folder is a holotape: its .ogg files are the tapes, and an optional holotape.xml gives the title and type
(<metadata><title>...</title><type>...</type></metadata>, the original format), and optional <tape file="x.ogg">Name</tape>
lines name each tape (otherwise they're numbered "Title 01", "Title 02"...). Add your own the same way.
"""
import os
import xml.etree.ElementTree as ElementTree

import mutagen

import settings

FOLDER = "holotapes"
START_DELAY = 0.8       # seconds a tape must stay selected before it goes in
INSERT_TAIL = 0.4       # the tape starts this long before the insert sound ends (its quiet tail)


def minutes(seconds):
    return "%d:%02d" % (seconds // 60, seconds % 60)


def scan(folder=FOLDER):
    """[(label, path, stats)] for every tape, in folder order."""
    tapes = []
    if not os.path.isdir(folder):
        return tapes
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        files = sorted(f for f in os.listdir(path) if f.endswith(".ogg")) if os.path.isdir(path) else []
        if not files:
            continue
        title, kind, named = name.replace("_", " "), "Audio", []
        try:
            metadata = ElementTree.parse(os.path.join(path, "holotape.xml")).getroot().find("metadata")
            title = (metadata.findtext("title") or title).strip()
            kind = (metadata.findtext("type") or kind).strip()
            # <tape file="x.ogg">Name</tape>: list (and name) the tapes; spouse="Nate"/"Nora" keeps only the
            # recording matching settings.HOLOTAPE_SPOUSE
            for tape in metadata.findall("tape"):
                spouse = tape.get("spouse")
                if tape.get("file") in files and (not spouse or spouse.lower() == settings.HOLOTAPE_SPOUSE.lower()):
                    named.append((tape.get("file"), (tape.text or title).strip()))
        except (OSError, ElementTree.ParseError, AttributeError):
            pass
        if not named:
            named = [(file, title if len(files) == 1 else "%s %02d" % (title, number))
                     for number, file in enumerate(files, 1)]
        for number, (file, label) in enumerate(named, 1):
            tape = os.path.join(path, file)
            try:
                length = minutes(mutagen.File(tape).info.length)
            except (AttributeError, mutagen.MutagenError):
                length = "?"
            stats = [["Holotape", title], ["Type", kind], ["Tape", "%d of %d" % (number, len(named))],
                     ["Length", length]]
            tapes.append((label, tape, stats))
    return tapes
