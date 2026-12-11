"""Boot step 3: Vault Boy gives a thumbs up under a pulsing "INITIATING...", then the STAT tab opens (F1)."""
import os
import time

import pygame

import game
import pypboy
import settings


class Module(pypboy.SubModule):
    label = "hidden"

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)
        self.thumbs = Thumbs()
        self.thumbs.rect[0] = 200
        self.thumbs.rect[1] = 110
        self.add(self.thumbs)

        if settings.SOUND_ENABLED:
            self.sound = pygame.mixer.Sound('sounds/pipboy/BootSequence/UI_PipBoy_BootSequence_C.ogg')
            self.sound.set_volume(settings.VOLUME)

    def handle_resume(self):
        if settings.SOUND_ENABLED:
            self.sound.play()
        self.thumbs.handle_resume()
        super(Module, self).handle_resume()


class Thumbs(game.Entity):
    """Plays images/boot/*.png in FRAMEORDER at 8 fps; when it has played once, opens the STAT tab."""
    FRAMEORDER = [0] * 11 + [1, 2] + [0] * 8 + [3, 4, 5, 6] + [7] * 19

    def __init__(self):
        super(Thumbs, self).__init__()
        self.image = pygame.Surface((180, 300))
        self.image.fill((0, 0, 0))
        self.animation_time = 0.125
        self.index = 0
        self.prev_time = 0

        # "INITIATING..." pulses: green ramps 0 -> 135 -> 15 and repeats
        self.brightness = list(range(0, 150, 15)) + list(range(150, 0, -15))
        self.brightness_index = 0

        path = "./images/boot"
        self.images = [pygame.image.load(path + "/" + f).convert_alpha()
                       for f in sorted(os.listdir(path)) if f.endswith(".png")]

    def render(self):
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        self.prev_time = now

        # Played once: loop it and switch to the STAT tab
        if self.index >= len(self.FRAMEORDER):
            self.index = 0
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1))

        self.image.fill((0, 0, 0))
        self.image.blit(self.images[self.FRAMEORDER[self.index]], (0, 0))
        self.index += 1

        self.brightness_index = (self.brightness_index + 1) % len(self.brightness)
        color = (0, self.brightness[self.brightness_index], 0)
        settings.FreeRobotoB[29].render_to(self.image, (10, 270), "INITIATING...", color)

    def handle_resume(self):
        self.index = 0
