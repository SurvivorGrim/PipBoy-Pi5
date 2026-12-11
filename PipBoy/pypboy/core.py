import pygame
import game
import pypboy.ui
import settings

from pypboy.modules import data
from pypboy.modules import items
from pypboy.modules import stats
from pypboy.modules import boot
from pypboy.modules import map
from pypboy.modules import radio

# How many sub-pages each top tab has (the Pi's encoder click cycles through them)
SUBMENU_COUNT = {pygame.K_F1: 3, pygame.K_F2: 5, pygame.K_F3: 3, pygame.K_F4: 1, pygame.K_F5: 1}

# Radio keys go straight to the radio, whichever tab is showing
RADIO_KEYS = (pygame.K_PAGEUP, pygame.K_PAGEDOWN,   # volume up / down
              pygame.K_INSERT)                      # radio off / on


class Pypboy(game.core.Engine):
    """The whole Pip-Boy: owns the screen, the always-on effects and the top-level tabs (modules)."""

    def __init__(self, *args, **kwargs):
        super(Pypboy, self).__init__(*args, **kwargs)
        self.init_persistent()
        self.init_modules()

    def init_persistent(self):
        """Effects drawn on top of every screen: the static line pattern and the sweeping glow band."""
        self.root_persitant.add(pypboy.ui.Overlay())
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
            elif event.key in RADIO_KEYS:
                settings.radio.handle_radio_event(event)
            elif event.key in settings.ACTIONS:
                self.handle_action(settings.ACTIONS[event.key])

        elif event.type == pygame.QUIT:
            self.running = False

        elif event.type in (settings.EVENTS['SONG_END'], settings.EVENTS['PLAYPAUSE']):
            if settings.SOUND_ENABLED and hasattr(settings, 'radio'):
                settings.radio.handle_radio_event(event)

    def run(self):
        """Main loop: wait for the next frame, handle input, draw."""
        self.running = True
        while self.running:
            self.tick()
            for event in pygame.event.get():
                self.handle_event(event)
                if hasattr(self, 'active'):
                    self.active.handle_event(event)
            self.render()

        try:
            pygame.mixer.quit()
        except Exception as e:
            print(e)
