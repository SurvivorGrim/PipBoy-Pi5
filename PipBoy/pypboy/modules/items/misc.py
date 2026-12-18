"""INV > MISC: settings.MISC, followed by the audio holotapes from the holotapes/ folder (as in Fallout 4, where
holotapes and notes live under MISC).

Turning the dial onto a tape plays it (after a short pause, so scrolling past doesn't start every one, and after
the insert sound). As in the game there's no eject: a tape plays to the end, another tape replaces it, or the
radio off/on key stops it. Tapes play through the radio, so the RADIO tab shows the waveform, and the station
comes back after.
"""
import time

import pygame

import game
import pypboy
import settings
from pypboy.modules.items import holotapes
from pypboy.modules.radio import live_radio


class Module(pypboy.ListPage):
    label = "MISC"
    tab = "INV"
    footer_sections = settings.FOOTER_MISC

    def __init__(self, *args, **kwargs):
        self.tapes = holotapes.scan()
        self.first_tape = len(settings.MISC)              # index of the first tape (after the MISC items)
        self.items = list(settings.MISC) + [[label, "", "", "", stats] for label, path, stats in self.tapes]
        super(Module, self).__init__(*args, **kwargs)

        self.pending = None             # (tape index, time selected) waiting to play
        self.shown = None               # holotape the list was last drawn for
        self.menu.callbacks = [None] * len(settings.MISC) + [lambda i=i: self.choose(i) for i in range(len(self.tapes))]
        self.add(game.Ticker(self.update, 0.1))
        if settings.SOUND_ENABLED and self.tapes:
            self.insert_sfx = pygame.mixer.Sound("sounds/pipboy/Holotape/UI_Pipboy_Holotape_Insert_01.ogg")
            self.insert_sfx.set_volume(settings.VOLUME)

    def marked(self, index):
        if index >= self.first_tape:
            return live_radio.holotape == self.tapes[index - self.first_tape][1]
        return super(Module, self).marked(index)

    def choose(self, tape):
        self.pending = (tape, time.time())

    def update(self):
        """Start the chosen tape once the dial has rested on it; redraw the marker when the playing tape changes."""
        if self.pending and time.time() - self.pending[1] >= holotapes.START_DELAY:
            tape, _ = self.pending
            self.pending = None
            label, path, stats = self.tapes[tape]
            if live_radio.holotape != path and hasattr(settings, "radio"):
                # The tape goes in (clunk), then it plays: start it as the insert sound's last click fades
                delay = 0
                if settings.SOUND_ENABLED:
                    self.insert_sfx.play()
                    delay = max(0, self.insert_sfx.get_length() - holotapes.INSERT_TAIL)
                settings.radio.play_holotape(path, "HOLOTAPE / " + label, delay)
        if live_radio.holotape != self.shown:
            self.shown = live_radio.holotape
            self.menu.redraw()

    def handle_pause(self):
        self.pending = None             # leaving the page before the delay: don't start it
        super(Module, self).handle_pause()
