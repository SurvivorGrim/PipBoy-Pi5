"""Boot step 2: the PIP-OS screen types itself out with a blinking cursor, scrolls up, then goes to step 3 (key 3)."""
import time

import pygame

import game
import pypboy
import settings

# Script for the screen, one entry per step. Normal strings are typed out a character per tick.
# Special one-character entries take one tick each:
#   "▯" cursor at the top left    "~" blank at the top left    (the opening blink)
#   "@" cursor after the last line    "^" blank after the last line    (the closing blink)
SCRIPT = (["▯", "▯", "▯", "~", "~", "~", "~", "~"] * 3 + [
    "*************** PIP-05 (R) V7 .1.0.8 ************** ",
    " ",
    " ",
    " ",
    "COPYRIGHT 2075 ROBCO(R) ",
    "LOADER VI.1 ",
    "EXEC VERSION 41.10 ",
    "264k RAM SYSTEM ",
    "38911 BYTES FREE ",
    "NO HOLOTAPE FOUND ",
    "LOAD ROM(1): DEITRIX 303 ",
] + (["@"] * 12 + ["^"] * 12) * 4 + ["@"] * 12)

END_CURSOR_POS = (337, 241)     # where "@"/"^" draw, just after "LOAD ROM(1): DEITRIX 303"


class Module(pypboy.SubModule):
    label = "hidden"

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)
        self.pipos = Pipos()
        self.add(self.pipos)
        if settings.SOUND_ENABLED:
            self.sound = pygame.mixer.Sound('sounds/pipboy/BootSequence/UI_PipBoy_BootSequence_B.ogg')
            self.sound.set_volume(settings.VOLUME)

    def handle_pause(self):
        if settings.SOUND_ENABLED:
            self.sound.stop()
        super(Module, self).handle_pause()

    def handle_resume(self):
        # Start the screen over from a blank page
        self.pipos.reset()
        if settings.SOUND_ENABLED:
            self.sound.play()
        super(Module, self).handle_resume()


class Pipos(game.Entity):
    """Types out SCRIPT at BOOT_TYPE_TICKS steps per second, then scrolls the page up 5 px per step."""

    def __init__(self):
        super(Pipos, self).__init__()
        self.image = pygame.surface.Surface((settings.WIDTH, 270))
        self.prev_time = 0
        self.animation_time = 1.0 / settings.BOOT_TYPE_TICKS
        self.reset()

    def reset(self):
        self.top = 0
        self.line = 0       # SCRIPT entry being typed
        self.char = 0       # characters of it typed so far
        self.y = 0          # y of the line being typed
        self.rect[0] = 0
        self.rect[1] = 0
        self.image.fill((0, 0, 0))

    def draw(self, text, pos):
        self.image.blit(settings.TechMono[26].render(text, True, settings.bright, (0, 0, 0)), pos)

    def render(self):
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        # Step the clock by exactly one tick (not to 'now'), so 60 fps frames still give BOOT_TYPE_TICKS a second
        self.prev_time = max(self.prev_time + self.animation_time, now - self.animation_time)

        if self.line >= len(SCRIPT):
            # Finished typing: scroll up, then move on to the next boot step
            self.top -= 5
            self.rect[1] = round(self.top)
            if self.top <= -500:
                self.top = 0
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_3))
        else:
            text = SCRIPT[self.line]
            if text == "▯":
                self.draw("▯", (0, 0))
                self.line += 1
            elif text == "~":
                self.draw(" ", (0, 0))
                self.line += 1
            elif text == "^":
                self.draw(" ", END_CURSOR_POS)
                self.line += 1
            elif text == "@":
                self.draw("▯", END_CURSOR_POS)
                self.line += 1
            elif self.char >= len(text):
                # Line done: draw it without the cursor and move down
                self.char = 0
                self.line += 1
                self.draw(text, (0, self.y))
                self.y += 24
            else:
                # Typed so far, plus the cursor
                self.draw(text[0:self.char] + "▯", (0, self.y))
        # (The opening blink also advances char, so the first line starts part-typed - that's the original look.)
        self.char += 1
