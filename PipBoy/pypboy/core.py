"""The Pip-Boy itself: the main loop, the tabs, and the device-level features - screen sleep, safe shutdown,
the background hum and the whole-screen effects."""
import shlex
import subprocess
import time

import pygame

import game
import pypboy.effects
import pypboy.ui
import settings

from pypboy.modules import data
from pypboy.modules import items
from pypboy.modules import stats
from pypboy.modules import boot
from pypboy.modules import map
from pypboy.modules import radio

# How many sub-pages each top tab has (the Pi's encoder click cycles through them)
SUBMENU_COUNT = {pygame.K_F1: 3, pygame.K_F2: 8, pygame.K_F3: 4, pygame.K_F4: 2, pygame.K_F5: 1}

# Radio keys go straight to the radio, whichever tab is showing
RADIO_KEYS = (pygame.K_PAGEUP, pygame.K_PAGEDOWN,   # volume up / down
              pygame.K_INSERT)                      # radio off / on

SHUTDOWN_KEY = pygame.K_F10     # the Pi sends this when the encoder button is held for 3 seconds
SHUTDOWN_SECONDS = 3            # countdown before switching off (any other input cancels it)


class Pypboy(game.core.Engine):
    """The whole Pip-Boy: owns the screen, the always-on effects and the top-level tabs (modules)."""

    def __init__(self, *args, **kwargs):
        super(Pypboy, self).__init__(*args, **kwargs)
        self.effects = pypboy.effects.ScreenEffects(self.screen)
        self.last_input = time.time()
        self.sleeping = False
        self.shutdown_at = None         # time the countdown ends, while one is running
        self.hum = None
        self.init_persistent()
        self.init_modules()

    def init_persistent(self):
        """Effects drawn on top of every screen: the static line pattern and the sweeping glow band."""
        self.root_persitant.add(pypboy.ui.Overlay())
        if getattr(settings, "SCANLINE_BAND", True):
            self.root_persitant.add(pypboy.ui.Scanlines())

    def init_modules(self):
        """Create every tab once, then show the start screen."""
        self.modules = {
            "radio": radio.Module(self),
            "map": map.Module(self),
            "data": data.Module(self),
            "items": items.Module(self),
            "stats": stats.Module(self),
            "boot": boot.Module(self),
        }
        self.switch_module(settings.STARTER_MODULE)

    def switch_module(self, module):
        """Pause the current tab and show another one."""
        if module not in self.modules:
            print("Module '%s' not implemented." % module)
            return
        if hasattr(self, 'active'):
            self.active.handle_action("pause")
            self.remove(self.active)
        self.active = self.modules[module]
        self.active.parent = self
        self.active.handle_action("resume")
        self.add(self.active)
        if module != "boot":
            self.start_hum()

    def handle_action(self, action):
        """'module_xxx' switches tabs; anything else goes to the current tab."""
        if action.startswith('module_'):
            self.switch_module(action[7:])
        elif hasattr(self, 'active'):
            self.active.handle_action(action)

    def handle_event(self, event):
        """Global keys and events. (run() also passes every event to the current tab.)"""
        if event.type == pygame.KEYDOWN:
            if event.key in SUBMENU_COUNT:
                settings.submenucount = SUBMENU_COUNT[event.key]
                settings.currentmenu = 1

            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.key == SHUTDOWN_KEY:
                self.shutdown_at = time.time() + SHUTDOWN_SECONDS
            elif event.key in RADIO_KEYS:
                settings.radio.handle_radio_event(event)
            elif event.key in settings.ACTIONS:
                self.handle_action(settings.ACTIONS[event.key])

        elif event.type == pygame.QUIT:
            self.running = False

        elif event.type in (settings.EVENTS['SONG_END'], settings.EVENTS['PLAYPAUSE'], settings.EVENTS['HOLOTAPE_START']):
            if settings.SOUND_ENABLED and hasattr(settings, 'radio'):
                settings.radio.handle_radio_event(event)

    def input_swallowed(self, event):
        """Key presses that only wake the screen or cancel/confirm a shutdown, instead of doing their usual job."""
        if event.type != pygame.KEYDOWN:
            return False
        self.last_input = time.time()
        if self.sleeping:
            self.wake()
        elif self.shutdown_at:
            if event.key == SHUTDOWN_KEY:
                self.shutdown_at = time.time()      # pressed again: don't wait
                return True
            self.shutdown_at = None                 # anything else cancels
        else:
            return False
        # The Pi's encoder click counts pages as it sends them: this one didn't turn the page, so re-sync
        settings.currentmenu = self.active.currentSubmodule + 1
        return True

    # ---- screen sleep ----

    def check_sleep(self):
        """Blank the screen after SCREEN_SLEEP_MINUTES without input (0 = never). The radio keeps playing."""
        minutes = getattr(settings, "SCREEN_SLEEP_MINUTES", 0) or 0
        if (not self.sleeping and minutes > 0 and self.shutdown_at is None and self.active is not self.modules["boot"]
                and time.time() - self.last_input >= minutes * 60):
            self.sleeping = True
            if self.hum:
                self.hum.pause()
            for _ in range(2):              # both buffers, on a double-buffered display
                self.window.fill(settings.black)
                pygame.display.flip()

    def wake(self):
        self.sleeping = False
        self.last_frame = None          # the screen was blanked: send the whole picture again
        if self.hum:
            self.hum.unpause()

    # ---- hum ----

    def start_hum(self):
        """The Pip-Boy's quiet electrical hum, looped on its own channel once the boot sequence is over."""
        volume = getattr(settings, "HUM_VOLUME", 0)
        if self.hum or not settings.SOUND_ENABLED or not volume:
            return
        try:
            pygame.mixer.set_reserved(1)            # channel 0 is the hum's; other sounds never take it
            self.hum = pygame.mixer.Channel(0)
            self.hum.set_volume(volume)
            self.hum.play(pygame.mixer.Sound("sounds/pipboy/UI_PipBoy_Hum_LP.ogg"), loops=-1)
        except pygame.error as err:
            print("Hum not available:", err)
            self.hum = None

    # ---- safe shutdown ----

    def draw_shutdown(self):
        """The countdown box, over whatever is on screen."""
        left = max(0, self.shutdown_at - time.time())
        box = pygame.Rect(0, 0, 300, 80)
        box.center = (settings.WIDTH // 2, settings.HEIGHT // 2)
        pygame.draw.rect(self.screen, settings.black, box)
        pygame.draw.rect(self.screen, settings.bright, box, 2)
        for text, font, y in (("SHUTTING DOWN IN %d" % (int(left) + 1) if left > 0 else "SHUTTING DOWN...",
                               settings.FreeRobotoB[22], 14),
                              ("TURN THE DIAL OR PRESS ANY KEY TO CANCEL", settings.FreeRobotoR[12], 52)):
            rect = font.get_rect(text)
            font.render_to(self.screen, (box.centerx - rect.width // 2, box.top + y), text, settings.bright)

    def shutdown(self):
        """Save, then power off the Pi (SHUTDOWN_COMMAND); on a desktop just close the program."""
        settings.save_settings()        # the system will stop us without running exit handlers
        command = getattr(settings, "SHUTDOWN_COMMAND", None)
        if command is None and settings.PI:
            command = "sudo -n shutdown -h now"
        if command:
            print("Shutting down:", command)
            try:
                if subprocess.call(shlex.split(command)) != 0:
                    subprocess.call(["systemctl", "poweroff"])     # no sudo rights: ask systemd instead
            except OSError as err:
                print("Shutdown failed:", err)
        self.running = False

    # ---- main loop ----

    def render(self):
        """Draw the frame, then the shutdown box and the screen effects on top. Nothing is drawn while asleep."""
        if self.sleeping:
            return
        self.draw()
        if self.shutdown_at:
            self.draw_shutdown()
        self.effects.apply(self.screen)
        self.present()

    def run(self):
        """Main loop: wait for the next frame, handle input, draw."""
        self.running = True
        while self.running:
            if self.sleeping:
                self.clock.tick(10)             # asleep: just watch for input (and keep the radio going)
            else:
                self.tick()
            for event in pygame.event.get():
                if self.input_swallowed(event):
                    continue
                self.handle_event(event)
                if hasattr(self, 'active'):
                    self.active.handle_event(event)
            if self.shutdown_at and time.time() >= self.shutdown_at:
                self.render()
                self.shutdown()
            self.check_sleep()
            self.render()

        try:
            pygame.mixer.quit()
        except Exception as e:
            print(e)
