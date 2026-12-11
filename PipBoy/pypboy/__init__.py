"""Base classes for the Pip-Boy screens: a BaseModule is a top tab (STAT, INV, DATA, MAP, RADIO),
a SubModule is one page inside it (e.g. STAT > SPECIAL)."""
import pygame

import game
import pypboy.ui
import settings


class BaseModule(game.EntityGroup):
    """A top-level tab. Holds its submodules, the submenu bar, and forwards input to the active submodule."""
    submodules = []
    currentSubmodule = 0
    # Parts of the UI frame this tab hides: (top menu, submenu bar, item menu, footer)
    hidden = (False, False, False, False)

    def __init__(self, boy, *args, **kwargs):
        super(BaseModule, self).__init__()
        self.active = None
        self.pypboy = boy
        self.position = (0, 50)

        # Submenu bar listing the submodule labels
        self.submenu = pypboy.ui.SubMenu()
        self.submenu.menu = [mod.label for mod in self.submodules]
        self.submenu.selected = self.submenu.menu[0]
        self.submenu.position = (73, 93)
        self.add(self.submenu)

        self.action_handlers = {
            "pause": self.handle_pause,
            "resume": self.handle_resume
        }

        self.switch_submodule(0)

    def switch_submodule(self, module):
        """Pause the current submodule and show submodule number `module` (0-based)."""
        if module < len(self.submodules):
            if self.active:
                self.active.handle_action("pause")
                self.remove(self.active)
            self.active = self.submodules[module]
            self.active.parent = self
            self.active.handle_action("resume")
            self.submenu.select(self.submenu.menu[module])
            self.add(self.active)
            self.currentSubmodule = module
        else:
            print("No submodule at %d" % module)

    def handle_action(self, action, value=0):
        """knob_N switches submodule; pause/resume are handled here; everything else goes to the active submodule."""
        if action.startswith("knob_"):
            self.switch_submodule(int(action[-1]) - 1)
        elif action in self.action_handlers:
            self.action_handlers[action]()
        elif self.active:
            self.active.handle_action(action, value)

    def handle_event(self, event):
        """Pass raw pygame events to the active submodule."""
        if self.active:
            self.active.handle_event(event)

    def handle_pause(self):
        """Tab left: reset to its first page."""
        self.paused = True
        self.currentSubmodule = 0
        self.switch_submodule(0)

    def handle_resume(self):
        """Tab entered: show/hide the UI frame for this tab and resume its current page."""
        settings.hide_top_menu, settings.hide_submenu, settings.hide_main_menu, settings.hide_footer = self.hidden
        self.active.handle_action("resume")


class SubModule(game.EntityGroup):
    """One page of a tab. Subclasses add sprites and may set self.menu to receive dial_up/dial_down."""

    def __init__(self, parent, *args, **kwargs):
        super(SubModule, self).__init__()
        self.parent = parent
        self.paused = True

        self.action_handlers = {
            "pause": self.handle_pause,
            "resume": self.handle_resume
        }

        if settings.SOUND_ENABLED:
            self.submodule_change_sfx = pygame.mixer.Sound('sounds/pipboy/UI_Pipboy_OK.ogg')
            self.submodule_change_sfx.set_volume(settings.VOLUME)

    def handle_action(self, action, value=0):
        """dial_* scrolls this page's menu (if any); pause/resume are handled here."""
        if action.startswith("dial_"):
            if hasattr(self, "menu"):
                self.menu.handle_action(action)
        elif action in self.action_handlers:
            self.action_handlers[action]()

    def handle_event(self, event):
        """Override to react to raw pygame events."""
        pass

    def handle_pause(self):
        self.paused = True

    def handle_resume(self):
        """Page shown: play the click (only if it was actually paused)."""
        if self.paused:
            self.paused = False
            if settings.SOUND_ENABLED:
                self.submodule_change_sfx.play()


class ListPage(SubModule):
    """A page that is just a scrolling item list, with the tab bar and a footer.
    Subclasses set: label (page name), tab (top menu label), items (settings list), footer_sections (a list, or a
    function returning one), and optionally box (x, y, width) for the description/stats box. Items named in
    settings.EQUIPPED get the "equipped" square; override marked() to change that."""
    tab = ""
    items = []
    footer_sections = []
    box = None

    def __init__(self, *args, **kwargs):
        super(ListPage, self).__init__(*args, **kwargs)

        self.menu = pypboy.ui.Menu(self.items, box=self.box, marked=self.marked)
        self.menu.rect[0] = settings.menu_x
        self.menu.rect[1] = settings.menu_y
        self.add(self.menu)

        self.topmenu = pypboy.ui.TopMenu()
        self.topmenu.label = self.tab
        self.topmenu.title = settings.MODULE_TEXT
        self.add(self.topmenu)

        self.footer = pypboy.ui.Footer(self.footer_sections)
        self.add(self.footer)

    def marked(self, index):
        return self.items[index][0] in settings.EQUIPPED
