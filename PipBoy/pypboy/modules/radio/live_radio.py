"""RADIO tab: stations from sounds/radio/<folder>/ with a live waveform display.

Every station is always "broadcasting": what's on is worked out from the real clock, so tuning in lands on
whatever song (and point in it) the station is playing right now - the same after a restart. Nothing plays
until you pick a station. A background thread decodes each new song for the waveform, so the UI never stalls.

Holotapes (INV > HOLOTAPES) play through here too: a tape interrupts the station, and when it ends (or Ins is
pressed) the station comes back on.
"""
import configparser
import zlib
import os
import random
import threading
import time

import mutagen
import numpy as np
import pygame

import game
import pypboy
import settings

# Now-playing state shared between the station, the waveform thread and the Animation sprite
song = None            # file being played (None = radio off)
song_id = 0            # bumped on every play(), so the thread knows a new waveform is needed
start_pos = 0          # seconds into the song where playback started
song_length = 0        # seconds
waveform = None        # the song's sound as mono samples (numpy int16); None while being decoded
sample_rate = 44100    # samples per second in `waveform` (the mixer's rate)
peak = 1               # loudest sample in the song, to scale the line
holotape = None        # file of the holotape playing or being inserted (None = the radio has the speaker)
holotape_pending = None    # (file, footer text) waiting for the insert sound to finish


def generate_waveform():
    """Background thread: whenever a new song starts, decode it to mono samples for the waveform display."""
    global waveform, sample_rate, peak
    done_id = 0
    while True:
        current, current_id = song, song_id
        if current_id == done_id or not current or not current.endswith(".ogg"):
            time.sleep(0.1)
            continue
        done_id = current_id
        print("Generating waveform for", current)

        samples = pygame.sndarray.array(pygame.mixer.Sound(current))
        if samples.ndim == 2:                       # stereo: average the channels
            samples = ((samples[:, 0].astype(np.int32) + samples[:, 1]) // 2).astype(np.int16)
        # Publish only if the song hasn't changed meanwhile
        if song_id == current_id:
            sample_rate = pygame.mixer.get_init()[0]
            peak = max(int(np.abs(samples.astype(np.int32)).max()), 1)
            waveform = samples


waveform_thread = threading.Thread(target=generate_waveform, daemon=True)
waveform_thread.start()


class Module(pypboy.SubModule):
    label = "hidden"

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)
        self.audiofolders = 'sounds/radio/'

        # The graph fills the space right of the station list, down to just above the footer; the waveform sits
        # inside its axes
        self.grid = Grid(250, 248)
        self.grid.rect[0] = 215
        self.grid.rect[1] = 40
        self.add(self.grid)

        self.animation = Animation(234, 226)
        self.animation.rect[0] = 216
        self.animation.rect[1] = 44
        self.add(self.animation)

        # One RadioStation per folder; the station list is the menu
        self.stations = [RadioStation(*data) for data in self.get_station_data()]
        self.station_menu = [[station.label] for station in self.stations]
        self.active_station = None
        self.paused = False
        settings.radio = self     # pypboy/core.py sends radio keys and song events here

        self.topmenu = pypboy.ui.TopMenu()
        self.topmenu.label = "RADIO"
        self.topmenu.title = settings.MODULE_TEXT
        self.add(self.topmenu)

        # The radio starts off, so the menu starts on the "off" entry (or the top). Callbacks are attached
        # after the menu is built, so building it doesn't tune in - only turning the dial does.
        selected = next((i for i, station in enumerate(self.stations) if station.off), 0)
        self.menu = pypboy.ui.Menu(self.station_menu, [], selected, marked=self.on_air)
        self.menu.callbacks = [lambda i=i: self.select_station(i) for i in range(len(self.stations))]
        self.menu.rect[0] = settings.menu_x
        self.menu.rect[1] = settings.menu_y
        self.add(self.menu)

        self.footer = pypboy.ui.Footer(settings.FOOTER_RADIO)
        self.add(self.footer)

    def on_air(self, index):
        """True for the station you're listening to (marked in the list)."""
        station = self.stations[index]
        return station is self.active_station and not station.off and not self.paused and holotape is None

    def handle_resume(self):
        self.menu.redraw()          # a holotape may have started/stopped meanwhile
        super(Module, self).handle_resume()

    def select_station(self, station):
        """Tune to station number `station` (an "off" station silences the radio). Stops any holotape."""
        global holotape, holotape_pending
        holotape = None
        holotape_pending = None
        self.active_station = self.stations[station]
        settings.STATION = station
        self.paused = False
        if self.active_station.off:
            radio_off()
        else:
            self.active_station.tune(static=True)

    def play_holotape(self, path, title, delay=0):
        """Play a holotape from the start, interrupting the station. With a delay (the insert sound), the radio
        goes quiet first and the tape starts when the HOLOTAPE_START event arrives."""
        global holotape, holotape_pending
        holotape = path
        if delay <= 0:
            holotape_pending = None
            play(path, 0, title)
            return
        radio_off()
        settings.FOOTER_RADIO[0] = title
        holotape_pending = (path, title)
        pygame.time.set_timer(settings.EVENTS['HOLOTAPE_START'], int(delay * 1000), 1)

    def stop_holotape(self):
        """Holotape over (finished or stopped): back to the station, if one was on."""
        global holotape, holotape_pending
        holotape = None
        holotape_pending = None
        station = self.active_station
        if station and not station.off and not self.paused:
            station.tune(static=True)
        else:
            radio_off()
        self.menu.redraw()

    def handle_radio_event(self, event):
        """Song end/play-pause events, and the radio keys (PgUp/PgDn volume, Ins on/off)."""
        station = self.active_station
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            change_volume(+0.05 if event.key == pygame.K_PAGEUP else -0.05)
        elif event.type == settings.EVENTS['HOLOTAPE_START']:
            # Insert sound finished: start the tape (unless it was ejected or replaced meanwhile)
            if holotape_pending and holotape_pending[0] == holotape:
                path, title = holotape_pending
                self.play_holotape(path, title)
        elif event.type == settings.EVENTS['SONG_END']:
            # Stopping or replacing a song also fires SONG_END: only act if nothing is playing now.
            if not song or pygame.mixer.music.get_busy():
                return
            if holotape:
                self.stop_holotape()
            elif station and not station.off and not self.paused:
                # Re-tune a moment ahead, so we land at the start of the next song rather than the end of this one
                station.tune(at=time.time() + 0.25)
        elif event.type == settings.EVENTS['PLAYPAUSE'] or (event.type == pygame.KEYDOWN and event.key == pygame.K_INSERT):
            if holotape:
                self.stop_holotape()
            elif station and not station.off:
                # Off/on. Like a real radio, switching back on picks up the broadcast where it is now.
                if self.paused:
                    self.paused = False
                    station.tune(static=True)
                else:
                    self.paused = True
                    radio_off()
                self.menu.redraw()

    def get_station_data(self):
        """Scan sounds/radio/: each folder with .ogg files is a station. station.ini [metadata] may set
        station_name, ordered (False = shuffled into a new order each time the playlist comes round, worked out
        from the clock so the broadcast is still repeatable) and off (True = this entry switches the radio off).
        Returns [(name, files, lengths, off, ordered), ...]."""
        stations = []
        for f in sorted(os.listdir(self.audiofolders)):
            folder = self.audiofolders + f
            if not os.path.isdir(folder):
                continue
            files, lengths = self.load_files(folder)
            if not files:
                print("No .ogg files in:", folder)
                continue

            config = configparser.ConfigParser()
            config.read(folder + "/station.ini")
            name = config.get('metadata', 'station_name', fallback=os.path.basename(folder))
            try:
                ordered = config.getboolean('metadata', 'ordered', fallback=True)
                off = config.getboolean('metadata', 'off', fallback=False)
            except ValueError as err:
                print(err, "in", folder + "/station.ini")
                ordered, off = True, False

            stations.append((name, files, lengths, off, ordered))
        return stations

    @staticmethod
    def load_files(folder):
        """The folder's .ogg files (sorted) and their lengths in seconds."""
        files, lengths = [], []
        for file in sorted(os.listdir(folder)):
            if file.endswith(".ogg"):
                path = "./" + folder + "/" + file
                files.append(path)
                lengths.append(mutagen.File(path).info.length)
        return files, lengths


def radio_off():
    """Silence: stop the music, flat-line the waveform, clear the footer."""
    global song, start_pos, waveform
    song = None                     # first, so the SONG_END the stop causes is ignored
    pygame.mixer.music.stop()
    start_pos = 0
    waveform = None
    settings.FOOTER_RADIO[0] = ""


def play(path, offset, footer, length=None):
    """Start streaming `path` from `offset` seconds, publishing it as the now-playing song (the waveform thread
    picks it up) with `footer` as the footer text."""
    global song, song_id, start_pos, song_length, waveform
    if not settings.SOUND_ENABLED:
        return
    if length is None:
        try:
            length = mutagen.File(path).info.length
        except (AttributeError, mutagen.MutagenError):
            length = 0
    waveform = None
    song = path
    start_pos = offset
    song_length = length
    song_id += 1
    settings.FOOTER_RADIO[0] = footer
    print("Playing =", song, "length =", round(song_length, 2), "start_pos =", round(offset, 2))

    # Stream it (pygame.mixer.music supports a start offset; Sound doesn't)
    pygame.mixer.music.load(path)
    pygame.mixer.music.set_volume(settings.VOLUME)
    try:
        pygame.mixer.music.play(0, offset)
    except pygame.error:
        pygame.mixer.music.play(0, 0)


def change_volume(step):
    settings.VOLUME = min(1.0, max(0.0, settings.VOLUME + step))
    pygame.mixer.music.set_volume(settings.VOLUME)
    print("Volume", round(settings.VOLUME, 2))


class Animation(game.Entity):
    """The waveform display, like an oscilloscope: a thin line tracing the actual sound at this moment of the
    song (waveform_fps redraws a second)."""
    SAMPLES_PER_PIXEL = 8       # ~1/25 s of sound across the display: a few wiggles of the music

    def __init__(self, width, height):
        super(Animation, self).__init__()
        self.width, self.height = width, height
        self.image = pygame.Surface((self.width, self.height))
        self.animation_time = 1 / settings.waveform_fps
        self.prev_time = 0

    def flat_line(self):
        pygame.draw.line(self.image, settings.bright, (0, self.height // 2), (self.width - 1, self.height // 2))

    def render(self, *args, **kwargs):
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        self.prev_time = now
        self.image.fill((0, 0, 0))

        samples = waveform
        if not song:
            self.flat_line()
        elif samples is not None:
            # Where we are in the song -> the samples being heard now, averaged down to one per pixel
            song_time = start_pos + pygame.mixer.music.get_pos() / 1000.0
            step = self.SAMPLES_PER_PIXEL
            first = int(song_time * sample_rate)
            window = samples[first:first + self.width * step]
            if len(window) < self.width * step:
                self.flat_line()            # the very end of the song
                return
            values = window.reshape(self.width, step).mean(axis=1)
            middle = self.height / 2.0
            ys = middle - values * ((middle - 2) / peak)
            pygame.draw.aalines(self.image, settings.bright, False, list(zip(range(self.width), ys.tolist())))
        else:
            # Song still being decoded
            self.flat_line()
            settings.FreeRobotoB[18].render_to(self.image, (5, self.height // 2 + 20), "Locking onto signal...", settings.dim)


class Grid(game.Entity):
    """The tick-marked axes along the bottom and right of the waveform, drawn once: a long tick every 15 px,
    short ones every 5 px."""

    def __init__(self, width, height):
        super(Grid, self).__init__()
        self.image = pygame.Surface((width, height))
        self.image.fill((0, 0, 0))
        bottom, right = height - 1, width - 1
        for pos in range(15, width - 4, 5):         # (both rows start clear of the corner)
            length = 14 if pos % 15 == 0 else 9
            pygame.draw.line(self.image, settings.light, (right - pos, bottom), (right - pos, bottom - length), 2)
        for pos in range(15, height - 4, 5):
            length = 14 if pos % 15 == 0 else 9
            pygame.draw.line(self.image, settings.light, (right, bottom - pos), (right - length, bottom - pos), 2)


class RadioStation(object):
    """One station: a playlist that loops forever on the real clock. Each station is offset by its name, so they
    aren't all changing songs at the same moment. A shuffled station plays every song once per time round, in a
    new order each round; the order comes from the station name and the round number, so what's on air at any
    moment is the same after a restart."""

    static = None     # tuning crackle, shared by all stations

    def __init__(self, label, files, lengths, off=False, ordered=True):
        self.label = label
        self.files = list(files)
        self.song_lengths = list(lengths)
        self.off = off
        self.ordered = ordered
        self.station_length = sum(lengths) or 1
        self.offset = zlib.crc32(label.encode("utf-8")) % int(self.station_length)
        self._orders = {}     # round number -> play order (song indexes), for the last few rounds
        if RadioStation.static is None:
            RadioStation.static = pygame.mixer.Sound("sounds/pipboy/Radio/UI_Pipboy_Radio_StaticBackground_LP.ogg")
        pygame.mixer.music.set_endevent(settings.EVENTS['SONG_END'])

    def _shuffled(self, round_number):
        order = list(range(len(self.files)))
        random.Random("%s/%d" % (self.label, round_number)).shuffle(order)
        return order

    def order(self, round_number):
        """The play order (song indexes) for one time round the playlist."""
        if self.ordered or len(self.files) < 2:
            return list(range(len(self.files)))
        if round_number not in self._orders:
            order = self._shuffled(round_number)
            # Don't play the same song twice in a row where one round ends and the next begins
            if order[0] == self._shuffled(round_number - 1)[-1]:
                order[0], order[1] = order[1], order[0]
            if len(self._orders) > 4:
                self._orders.clear()
            self._orders[round_number] = order
        return self._orders[round_number]

    def position(self, at=None):
        """What's on air at time `at` (default now): (song index, seconds into that song)."""
        round_number, seconds = divmod((time.time() if at is None else at) + self.offset, self.station_length)
        order = self.order(int(round_number))
        for index in order[:-1]:
            if seconds < self.song_lengths[index]:
                return index, seconds
            seconds -= self.song_lengths[index]
        return order[-1], seconds

    def tune(self, at=None, static=False):
        """Play whatever this station is broadcasting right now, from the right point in the song."""
        if not settings.SOUND_ENABLED:
            return
        index, offset = self.position(at)
        if static:
            self.static.play()

        # Footer: "artist / title" from the file's tags
        path = self.files[index]
        try:
            tags = mutagen.File(path, easy=True)
            footer = tags['artist'][0] + " / " + tags['title'][0]
        except (KeyError, IndexError, TypeError, mutagen.MutagenError):
            footer = " / "
        play(path, offset, footer, self.song_lengths[index])
        self.static.stop()
