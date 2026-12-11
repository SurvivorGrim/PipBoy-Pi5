"""Whole-screen finishing touches, applied to every finished frame:
- THEME: the Pip-Boy colour. Everything is drawn in green; other themes recolour the frame at the end, through a
  lookup table on the green channel (so every screen, image and map follows the theme without changes).
- CRT_EFFECTS: a faint flicker and darkened corners, like an old curved screen.
"""
import math
import random
import time

import numpy as np
import pygame

import settings

# Colour of the brightest green in each theme (the in-game Pip-Boy presets). A user_settings.py THEME can also be
# an (r, g, b) tuple.
THEMES = {
    "green": None,                  # as drawn
    "amber": (255, 182, 66),
    "blue": (46, 207, 255),
    "white": (222, 236, 255),
}


def theme_colour():
    """The theme's (r, g, b), or None for plain green."""
    theme = getattr(settings, "THEME", "green")
    if isinstance(theme, (tuple, list)) and len(theme) == 3:
        return tuple(int(c) for c in theme)
    if str(theme).lower() not in THEMES:
        print("Unknown THEME %r - using green. Choose from: %s" % (theme, ", ".join(THEMES)))
    return THEMES.get(str(theme).lower())


class ScreenEffects(object):

    FLICKER_STEP = 0.06       # seconds between flicker brightness changes
    LEVELS = 16               # flicker brightness steps (each theme table is built once per step)

    def __init__(self, surface):
        self.size = surface.get_size()
        self.colour = theme_colour()
        self.crt = bool(getattr(settings, "CRT_EFFECTS", True))
        self.vignette = self.make_vignette(*self.size) if self.crt else None
        # Flicker changes every pixel, which an SPI screen can only show by resending the whole picture
        self.flicker = self.crt and not getattr(settings, "SPI_SCREEN", False)
        self.level = self.LEVELS - 1       # current flicker step (LEVELS-1 = full brightness)
        self.next_flicker = 0
        self.tables = {}                    # flicker step -> theme lookup table (mapped pixel values)

    @staticmethod
    def make_vignette(width, height):
        """Multiply mask: white in the middle, darker towards the corners."""
        x = (np.arange(width) - (width - 1) / 2.0) / (width / 2.0)
        y = (np.arange(height) - (height - 1) / 2.0) / (height / 2.0)
        distance = np.sqrt(x[:, None] ** 2 + y[None, :] ** 2) / math.sqrt(2)     # 0 centre .. 1 corner
        value = 255 * (1 - 0.38 * np.clip((distance - 0.45) / 0.55, 0, 1) ** 2)
        mask = pygame.Surface((width, height), 0, 32)
        pygame.surfarray.blit_array(mask, np.repeat(value[:, :, None], 3, axis=2).astype(np.uint8))
        return mask

    def brightness(self):
        """Flicker: mostly a barely-visible shimmer, with a rare deeper dip."""
        now = time.time()
        if now >= self.next_flicker:
            self.next_flicker = now + self.FLICKER_STEP
            if random.random() < 0.004:
                self.level = self.LEVELS - 6                    # the rare dip (~ every 15 s)
            else:
                self.level = self.LEVELS - 1 - random.randint(0, 2)
        return self.level

    def table(self, surface, level):
        """Lookup table: green value -> pixel value in the theme colour, at this flicker step."""
        if level not in self.tables:
            scale = 0.82 + 0.18 * level / (self.LEVELS - 1)
            green = np.arange(256) * scale / settings.bright[1]
            r, g, b = self.colour
            colours = np.clip(np.stack([green * r, green * g, green * b], axis=1), 0, 255).astype(int)
            self.tables[level] = np.array([surface.map_rgb(tuple(c)) for c in colours], dtype=np.uint32)
        return self.tables[level]

    def apply(self, surface):
        """Finish a frame in place."""
        if self.vignette:
            surface.blit(self.vignette, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        level = self.brightness() if self.flicker else self.LEVELS - 1
        if self.colour:
            green = pygame.surfarray.pixels_green(surface)
            pixels = self.table(surface, level)[green]
            del green                           # release the surface lock before writing
            pygame.surfarray.blit_array(surface, pixels)
        elif level < self.LEVELS - 1:
            k = int(255 * (0.82 + 0.18 * level / (self.LEVELS - 1)))
            surface.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
