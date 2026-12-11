"""Minimal sprite engine: a window, a frame clock, and sprite groups that are drawn every frame."""
import time

import numpy as np
import pygame

import settings


class Engine(object):

    def __init__(self, title, width, height, *args, **kwargs):
        super(Engine, self).__init__(*args, **kwargs)

        pygame.mixer.init()
        pygame.init()

        # Window. On the Pi (or with FULLSCREEN) the window is the 480x320 display; on a desktop it's WINDOW_SCALE
        # times bigger. Either way each frame is drawn on a 32-bit offscreen surface (self.screen) and copied
        # (or scaled) into the window at the end, so the whole-frame effects work whatever the display's format.
        if settings.FULLSCREEN or settings.PI:
            self.window = pygame.display.set_mode((width, height), pygame.FULLSCREEN | pygame.DOUBLEBUF | pygame.HWSURFACE)
        else:
            scale = max(1, int(getattr(settings, "WINDOW_SCALE", 1)))
            self.window = pygame.display.set_mode((width * scale, height * scale), pygame.DOUBLEBUF)
        self.screen = pygame.Surface((width, height), 0, 32)
        pygame.display.set_caption(title)
        pygame.mouse.set_visible(False)

        # Sprite groups: root_persitant (overlay, scanlines) is always drawn; self.groups holds the active module etc.
        self.groups = []
        self.root_persitant = EntityGroup()
        self.background = pygame.surface.Surface(self.screen.get_size())
        self.background.fill(settings.black)

        self.clock = pygame.time.Clock()
        self.last_frame = None      # the picture on an SPI screen, to send only what changed (present_changes)

    def render(self):
        """Draw one frame and show it. Pacing is done by tick(), not here."""
        self.draw()
        self.present()

    def draw(self):
        """Draw every sprite group onto the offscreen frame."""
        self.root_persitant.clear(self.screen, self.background)
        self.root_persitant.render()
        self.root_persitant.draw(self.screen)
        for group in self.groups:
            group.render()
            group.draw(self.screen)

    def present(self):
        """Copy the frame into the window (scaled up nearest-neighbour on a desktop, so pixels stay crisp)."""
        if getattr(settings, "SPI_SCREEN", False) and self.screen.get_size() == self.window.get_size():
            self.present_changes()
            return
        if self.screen.get_size() == self.window.get_size():
            self.window.blit(self.screen, (0, 0))
        else:
            pygame.transform.scale(self.screen, self.window.get_size(), self.window)
        pygame.display.flip()

    def present_changes(self):
        """SPI screens: send only the band of rows that changed since the last frame (the screen's driver resends
        whole rows anyway), and nothing at all if the picture didn't change."""
        pixels = pygame.surfarray.pixels2d(self.screen)
        if self.last_frame is None:
            rows = (0, pixels.shape[1])
            self.last_frame = pixels.copy()
        else:
            changed = np.flatnonzero((pixels != self.last_frame).any(axis=0))
            rows = (int(changed[0]), int(changed[-1]) + 1) if len(changed) else None
            if rows:
                self.last_frame[:, rows[0]:rows[1]] = pixels[:, rows[0]:rows[1]]
        del pixels                                  # unlock the surface
        if rows:
            area = pygame.Rect(0, rows[0], self.screen.get_width(), rows[1] - rows[0])
            self.window.blit(self.screen, area, area)
            pygame.display.update(area)
            if area.height == self.screen.get_height() and not getattr(settings, "SPI_FPS", None) \
                    and not getattr(self, "link_timed", False):
                self.link_timed = True
                self.match_screen_rate()

    def match_screen_rate(self):
        """SPI screens (SPI_FPS = None): time how fast the screen takes the full picture just sent, and run the
        game only as fast as the screen can show a half-screen change. Faster just draws frames nobody sees."""
        rate = spi_link_rate()
        if not rate:
            return                                  # can't tell: keep the current frame rate
        half_screen = self.screen.get_width() * self.screen.get_height()     # bytes: 16-bit pixels, half the rows
        low, high = getattr(settings, "SPI_FPS_RANGE", (8, 30))
        settings.frame_per_second = max(low, min(high, int(rate / half_screen)))
        print("SPI screen: %d kB/s, running at %d fps" % (rate / 1000, settings.frame_per_second))

    def tick(self):
        """Sleep until the next frame is due (keeps the CPU free between frames). Returns seconds since the last frame."""
        dt = self.clock.tick(settings.frame_per_second) / 1000.0

        # Optional fps readout every 2 s (settings.SHOW_FPS)
        if getattr(settings, "SHOW_FPS", False):
            now = time.time()
            if now - getattr(self, "_fps_shown", 0) >= 2:
                self._fps_shown = now
                print("fps: %.1f (target %d)" % (self.clock.get_fps(), settings.frame_per_second))
        return dt

    def add(self, group):
        """Start drawing a sprite group every frame."""
        if group not in self.groups:
            self.groups.append(group)

    def remove(self, group):
        """Stop drawing a sprite group."""
        if group in self.groups:
            self.groups.remove(group)


def spi_link_rate(timeout=1.0):
    """Bytes per second the SPI screen's link moves, timed from its transfer counter while a full picture is
    being sent (call right after sending one): from the first change seen to the last. None if unknown."""
    try:
        with open("/proc/fb") as f:
            fb = next(line.split()[0] for line in f if len(line.split()) > 1 and line.split()[1].startswith("fb_"))
        path = "/sys/class/graphics/fb%s/device/statistics/bytes_tx" % fb
        read = lambda: int(open(path).read())
        last = read()
    except (OSError, StopIteration, ValueError):
        return None
    first = latest = None                           # (bytes, time) of the first and latest change seen
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        time.sleep(0.002)
        now, t = read(), time.perf_counter()
        if now != last:
            latest = (now, t)
            first = first or latest
        elif latest and t - latest[1] > 0.1:        # quiet for 0.1 s: the picture has been sent
            break
        last = now
    if not first or latest[1] - first[1] < 0.02:
        return None
    return (latest[0] - first[0]) / (latest[1] - first[1])


class EntityGroup(pygame.sprite.LayeredDirty):
    """A sprite group whose members get a render() call (to update their image) before each draw."""

    def render(self):
        for entity in self:
            entity.render()


class Entity(pygame.sprite.DirtySprite):
    """Base sprite: a blank image, redrawn every frame (dirty=2), added onto the screen (BLEND_RGB_ADD)
    so black is transparent and green glows."""

    def __init__(self, dimensions=(0, 0), layer=0, *args, **kwargs):
        super(Entity, self).__init__(*args, **kwargs)
        self.image = pygame.surface.Surface(dimensions).convert_alpha()
        self.rect = self.image.get_rect()
        self.layer = layer
        self.dirty = 2
        self.blendmode = pygame.BLEND_RGB_ADD

    def render(self, *args, **kwargs):
        """Override to update self.image each frame."""
        pass

    def __str__(self):
        return "Entity"


class Ticker(Entity):
    """Invisible sprite that calls callback() every `interval` seconds while its page is on screen. (A page's
    own render() is never called - only its sprites' - so this is how a page runs periodic code.)"""

    def __init__(self, callback, interval):
        super(Ticker, self).__init__((0, 0))
        self.callback = callback
        self.interval = interval
        self.last = 0

    def render(self, *args, **kwargs):
        now = time.time()
        if now - self.last >= self.interval:
            self.last = now
            self.callback()
