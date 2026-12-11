"""INV > HOLOTAPES: audio holotapes from the holotapes/ folder.

Each sub-folder is a holotape: its .ogg files are the tapes, and an optional holotape.xml gives the title and type
(<metadata><title>...</title><type>...</type></metadata>, the original format). Add your own the same way.
Turning the dial onto a tape plays it (after a short pause, so scrolling past doesn't start every one, and after
the insert sound); "Eject" stops it. Tapes play through the radio, so the RADIO tab shows the waveform, and the station comes back after.
"""
import os
import time
import xml.etree.ElementTree as ElementTree

import mutagen
import pygame

import game
import pypboy
import settings
from pypboy.modules.radio import live_radio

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
        title, kind = name.replace("_", " "), "Audio"
        try:
            metadata = ElementTree.parse(os.path.join(path, "holotape.xml")).getroot().find("metadata")
            title = (metadata.findtext("title") or title).strip()
            kind = (metadata.findtext("type") or kind).strip()
        except (OSError, ElementTree.ParseError, AttributeError):
            pass
        for number, file in enumerate(files, 1):
            tape = os.path.join(path, file)
            try:
                length = minutes(mutagen.File(tape).info.length)
            except (AttributeError, mutagen.MutagenError):
                length = "?"
            label = title if len(files) == 1 else "%s %02d" % (title, number)
            stats = [["Holotape", title], ["Type", kind], ["Tape", "%d of %d" % (number, len(files))],
                     ["Length", length]]
            tapes.append((label, tape, stats))
    return tapes


class Module(pypboy.ListPage):
    label = "HOLOTAPES"
    tab = "INV"
    footer_sections = settings.FOOTER_MISC

    def __init__(self, *args, **kwargs):
        self.tapes = scan()
        self.items = [["Eject", "", "", "Stop the holotape that's playing."]]
        self.items += [[label, "", "", "", stats] for label, path, stats in self.tapes]
        if not self.tapes:
            self.items[0][3] = "No holotapes found. Put audio holotapes in the %s/ folder." % FOLDER
        super(Module, self).__init__(*args, **kwargs)

        self.pending = None             # (item, time selected) waiting to play
        self.shown = None               # holotape the list was last drawn for
        self.menu.callbacks = [self.eject] + [lambda i=i: self.choose(i) for i in range(1, len(self.items))]
        self.add(game.Ticker(self.update, 0.1))
        if settings.SOUND_ENABLED:
            self.insert_sfx = pygame.mixer.Sound("sounds/pipboy/Holotape/UI_Pipboy_Holotape_Insert_01.ogg")
            self.insert_sfx.set_volume(settings.VOLUME)

    def marked(self, index):
        return index > 0 and live_radio.holotape == self.tapes[index - 1][1]

    def choose(self, index):
        self.pending = (index, time.time())

    def eject(self):
        self.pending = None
        if live_radio.holotape and hasattr(settings, "radio"):
            settings.radio.stop_holotape()

    def update(self):
        """Start the chosen tape once the dial has rested on it; redraw the marker when the playing tape changes."""
        if self.pending and time.time() - self.pending[1] >= START_DELAY:
            index, _ = self.pending
            self.pending = None
            label, path, stats = self.tapes[index - 1]
            if live_radio.holotape != path and hasattr(settings, "radio"):
                # The tape goes in (clunk), then it plays: start it as the insert sound's last click fades
                delay = 0
                if settings.SOUND_ENABLED:
                    self.insert_sfx.play()
                    delay = max(0, self.insert_sfx.get_length() - INSERT_TAIL)
                settings.radio.play_holotape(path, "HOLOTAPE / " + label, delay)
        if live_radio.holotape != self.shown:
            self.shown = live_radio.holotape
            self.menu.redraw()

    def handle_pause(self):
        self.pending = None             # leaving the page before the delay: don't start it
        super(Module, self).handle_pause()
