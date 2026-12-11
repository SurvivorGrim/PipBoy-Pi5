"""STAT > STATUS: the walking Vault Boy with limb health bars and the equipment boxes.
With settings.LIVE_STATUS, RAD shows the CPU temperature and HP the battery level (if the Pi has a battery)."""
import os
import time

import pygame

import game
import pypboy
import pypboy.sysinfo as sysinfo
import pypboy.ui
import settings


class Module(pypboy.SubModule):
    label = "STATUS"

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)

        self.topmenu = pypboy.ui.TopMenu()
        self.topmenu.label = "STAT"
        self.topmenu.title = settings.MODULE_TEXT
        self.add(self.topmenu)

        self.health = Health()
        self.health.rect[0] = -100
        self.health.rect[1] = 30
        self.add(self.health)

        self.animation = Animation()
        self.animation.rect[0] = 200
        self.animation.rect[1] = 60
        self.add(self.animation)

        self.footer = pypboy.ui.Footer(settings.STATUS_FOOTER)
        self.add(self.footer)
        if settings.LIVE_STATUS:
            sysinfo.start()
            self.add(game.Ticker(self.update_hp, sysinfo.REFRESH))

    def update_hp(self):
        """HP = battery level, when there is a battery (STATUS_FOOTER is shared with SPECIAL and PERKS)."""
        level = sysinfo.get().get("battery")
        if level is not None:
            settings.STATUS_FOOTER[0] = "HP %d/100" % level
            settings.STATUS_FOOTER[3] = level


class Animation(game.Entity):
    """Vault Boy walking in place: legs cycle through images/stats/legs1 at 8 fps while body and head bob."""

    def __init__(self):
        super(Animation, self).__init__()
        self.image = pygame.Surface((100, 230))
        self.animation_time = 0.125              # 8 fps
        self.steps = list(range(4)) + list(range(4, 0, -1))   # bob offsets: 0 1 2 3 4 3 2 1
        self.index = 0
        self.prev_time = 0

        path = "./images/stats/legs1"
        self.images = [pygame.image.load(path + "/" + f).convert_alpha()
                       for f in sorted(os.listdir(path)) if f.endswith(".png")]
        self.head = pygame.image.load("images/stats/head1/1.png").convert_alpha()

    def render(self, *args, **kwargs):
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        self.prev_time = now

        if self.index >= len(self.images):
            self.index = 0
        step = self.steps[self.index]
        self.image.fill((0, 0, 0))
        self.image.blit(self.images[self.index], (5 + step // 20, 62 + step))
        self.image.blit(self.head, (22 + step // 20, 19 + step))
        self.index += 1


class Health(game.Entity):
    """The STATUS page's equipment boxes (icons and counts) and limb health bars. Drawn once, except the
    radiation count, which shows the CPU temperature (LIVE_STATUS) and is redrawn every couple of seconds."""
    RAD_BOX = (35 + 374, 20 + 205, 20, 27)
    RAD_TEXT = (35 + 378, 20 + 221)

    def __init__(self):
        super(Health, self).__init__()
        self.updated = 0
        self.rad_icon = pygame.image.load('images/stats/radiation.png').convert_alpha()
        self.image = pygame.Surface((480, 320))
        self.image.fill((0, 0, 0))

        # Equipment boxes along the bottom
        offsetx = 35
        offsety = 20
        pygame.draw.rect(self.image, settings.dim, (offsetx + 205, offsety + 205, 40, 27))  # gun
        pygame.draw.rect(self.image, settings.dim, (offsetx + 248, offsety + 205, 21, 27))  # ammo
        pygame.draw.rect(self.image, settings.dim, (offsetx + 280, offsety + 205, 45, 27))  # helmet
        pygame.draw.rect(self.image, settings.dim, (offsetx + 328, offsety + 205, 20, 27))  # armor
        pygame.draw.rect(self.image, settings.dim, (offsetx + 351, offsety + 205, 20, 27))  # energy
        pygame.draw.rect(self.image, settings.dim, (offsetx + 374, offsety + 205, 20, 27))  # radiation

        # Icons in the boxes
        for icon, x, y in (("gun", 210, 208), ("reticle", 253, 207), ("helmet", 290, 207),
                           ("shield", 334, 207), ("bolt", 358, 207), ("radiation", 378, 207)):
            self.image.blit(pygame.image.load('images/stats/%s.png' % icon).convert_alpha(), (offsetx + x, offsety + y))

        # Counts under the icons: ammo, armor, energy, radiation
        font = settings.FreeRobotoB[14]
        font.render_to(self.image, (offsetx + 252, offsety + 220), "18", settings.bright)
        font.render_to(self.image, (offsetx + 333, offsety + 220), "10", settings.bright)
        font.render_to(self.image, (offsetx + 354, offsety + 220), "20", settings.bright)
        self.draw_rad("10")

        # Limb health bars: head, arms, legs, torso
        for start, end in (((324, 35), (360, 35)), ((224, 85), (260, 85)), ((415, 85), (455, 85)),
                           ((224, 165), (260, 165)), ((415, 165), (455, 165)), ((324, 210), (360, 210))):
            pygame.draw.line(self.image, settings.bright, start, end, 7)

    def draw_rad(self, text):
        """(Re)draw the radiation box with its count."""
        x, y, w, h = self.RAD_BOX
        pygame.draw.rect(self.image, settings.dim, self.RAD_BOX)
        self.image.blit(self.rad_icon, (x + 4, y + 2))
        settings.FreeRobotoB[14].render_to(self.image, self.RAD_TEXT, text, settings.bright)

    def render(self, *args, **kwargs):
        now = time.time()
        if settings.LIVE_STATUS and now - self.updated >= sysinfo.REFRESH:
            self.updated = now
            temp = sysinfo.get().get("cpu_temp")
            if temp is not None:
                self.draw_rad(str(temp))
