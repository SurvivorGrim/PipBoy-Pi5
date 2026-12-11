"""Boot step 1: a wall of fake memory-check text scrolls up the screen, then hands over to PIP-OS (key 2)."""
import os
import time

import pygame

import game
import pypboy
import settings

BOOT_TEXT_FILE = os.path.join(os.path.dirname(__file__), "boot_text.txt")
BOOT_TEXT_HEIGHT = 1880     # height of the text surface; scrolling this far ends the step


def word_wrap(surf, text, font):
    """Draw text split on single spaces (so double spaces leave gaps), wrapping at the surface width."""
    font.origin = True
    width, height = surf.get_size()
    line_spacing = font.get_sized_height()
    x, y = 0, line_spacing
    space = font.get_rect('-')
    for word in text.split(' '):
        bounds = font.get_rect(word)
        if x + bounds.width + bounds.x >= width:
            x, y = 0, y + line_spacing
        font.render_to(surf, (x, y), word, settings.bright, None, 1)
        x += bounds.width + space.width
    return x, y


class Module(pypboy.SubModule):
    label = "hidden"

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)
        self.boot = Boot()
        self.boot.rect[0] = 0
        self.boot.rect[1] = 51
        self.add(self.boot)
        if settings.SOUND_ENABLED:
            self.sound = pygame.mixer.Sound('sounds/pipboy/BootSequence/UI_PipBoy_BootSequence_A.ogg')
            self.sound.set_volume(settings.VOLUME)

    def handle_pause(self):
        if settings.SOUND_ENABLED:
            self.sound.stop()
        super(Module, self).handle_pause()

    def handle_resume(self):
        # The first resume happens silently while the tab is being built (still paused then);
        # restart the scroll and the sound only when the boot tab is actually shown.
        if not self.paused:
            self.boot.top = 0
            if settings.SOUND_ENABLED:
                self.sound.play()
        super(Module, self).handle_resume()


class Boot(game.Entity):
    """The boot text, drawn once onto a tall surface that is then scrolled at BOOT_SCROLL_SPEED px/s."""

    def __init__(self):
        super(Boot, self).__init__()
        self.image = pygame.surface.Surface((settings.WIDTH, BOOT_TEXT_HEIGHT))
        self.rect[1] = 0
        self.top = 0
        self.prev_time = 0
        with open(BOOT_TEXT_FILE) as f:
            word_wrap(self.image, f.read(), settings.FreeTechMono[17])

    def render(self, *args, **kwargs):
        now = time.time()
        if self.prev_time == 0:
            self.prev_time = now
        delta_time = now - self.prev_time
        self.prev_time = now

        # Scroll by elapsed time (capped, so a stall doesn't jump the text)
        self.top -= settings.BOOT_SCROLL_SPEED * min(delta_time, 0.1)
        self.rect[1] = round(self.top)

        # All scrolled past: go to the PIP-OS screen
        if self.top <= -BOOT_TEXT_HEIGHT:
            self.top = 0
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
