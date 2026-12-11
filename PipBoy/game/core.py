"""Minimal sprite engine: a window, a frame clock, and sprite groups that are drawn every frame."""
import time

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
        if self.screen.get_size() == self.window.get_size():
            self.window.blit(self.screen, (0, 0))
        else:
            pygame.transform.scale(self.screen, self.window.get_size(), self.window)
        pygame.display.flip()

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
