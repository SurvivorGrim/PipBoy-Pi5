"""STAT > STATUS: the walking Vault Boy with limb health bars and the equipment boxes.
With settings.LIVE_STATUS, RAD shows the CPU temperature, and the footer shows live HP/LEVEL/XP (pypboy/player.py)."""
import os
import random
import time

import pygame

import game
import pypboy
import pypboy.player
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

        if settings.LIVE_STATUS:
            sysinfo.start()
        self.footer = pypboy.ui.Footer(pypboy.player.status_footer)
        self.add(self.footer)


class Animation(game.Entity):
    """Vault Boy walking in place: legs cycle through images/stats/legs1 at 8 fps while body and head bob.
    His face follows the Pi (LIVE_STATUS): irradiated when the CPU runs hot, hurt when the battery is low.
    Every 20-40 seconds he glances back over his shoulder or pulls a face for a moment."""
    HOT = 75            # CPU degrees C for the irradiated face
    LOW_BATTERY = 20    # percent for the hurt face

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
        # Faces: 1 normal, 2 hurt, 3 tongue out, 4 irradiated (5-7 are bandaged versions)
        self.faces = {n: pygame.image.load("images/stats/head1/%d.png" % n).convert_alpha() for n in (1, 2, 3, 4)}
        self.next_idle = time.time() + random.uniform(20, 40)
        self.idle_until = 0
        self.idle_head = None

    def face(self):
        """The head for how the Pi is doing."""
        if settings.LIVE_STATUS:
            info = sysinfo.get()
            if (info.get("cpu_temp") or 0) >= self.HOT:
                return self.faces[4]
            battery = info.get("battery")
            if battery is not None and battery < self.LOW_BATTERY:
                return self.faces[2]
        return self.faces[1]

    def render(self, *args, **kwargs):
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        self.prev_time = now

        head = self.face()
        if now >= self.next_idle:
            # Idle moment: look back (mirrored head) or pull a face
            self.idle_until = now + 1.5
            self.next_idle = now + random.uniform(20, 40)
            self.idle_head = random.choice(("glance", "tongue"))
        if now < self.idle_until:
            head = pygame.transform.flip(head, True, False) if self.idle_head == "glance" else self.faces[3]

        if self.index >= len(self.images):
            self.index = 0
        step = self.steps[self.index]
        self.image.fill((0, 0, 0))
        self.image.blit(self.images[self.index], (5 + step // 20, 62 + step))
        self.image.blit(head, (22 + step // 20, 19 + step))
        self.index += 1


def condition():
    """The character's condition from how the Pi is doing (LIVE_STATUS): radiation poisoning as the CPU heats up
    (the Pi starts slowing itself down at 80 C and more at 85), low health on a low battery. None = healthy."""
    if not settings.LIVE_STATUS:
        return None
    info = sysinfo.get()
    temp = info.get("cpu_temp") or 0
    for limit, text in ((85, "CRITICAL RADIATION POISONING"), (80, "ADVANCED RADIATION POISONING"),
                        (Animation.HOT, "MINOR RADIATION POISONING")):
        if temp >= limit:
            return text
    battery = info.get("battery")
    if battery is not None and battery < Animation.LOW_BATTERY:
        return "LOW HEALTH"
    return None


class Health(game.Entity):
    """The STATUS page's equipment boxes (icons and counts) and limb health bars. Drawn once, except the
    radiation count, which shows the CPU temperature (LIVE_STATUS), and the condition line under the boxes
    (radiation poisoning when the Pi runs hot), both redrawn every couple of seconds."""
    RAD_BOX = (35 + 374, 20 + 205, 20, 27)
    RAD_TEXT = (35 + 378, 20 + 221)
    CONDITION_AREA = (100, 254, 480, 15)        # under the boxes, above the footer (this image sits at x -100)
    CONDITION_CENTRE = 335                       # screen x 235, under the middle of the boxes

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
        self.shown_condition = None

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

    def draw_condition(self, text):
        """(Re)draw the condition line; None clears it."""
        pygame.draw.rect(self.image, (0, 0, 0), self.CONDITION_AREA)
        if text:
            font = settings.FreeRobotoB[12]
            width = font.get_rect(text).width
            font.render_to(self.image, (self.CONDITION_CENTRE - width // 2, self.CONDITION_AREA[1] + 2), text,
                           settings.bright)

    def render(self, *args, **kwargs):
        now = time.time()
        if settings.LIVE_STATUS and now - self.updated >= sysinfo.REFRESH:
            self.updated = now
            temp = sysinfo.get().get("cpu_temp")
            if temp is not None:
                self.draw_rad(str(temp))
            text = condition()
            if text != self.shown_condition:
                self.shown_condition = text
                self.draw_condition(text)
