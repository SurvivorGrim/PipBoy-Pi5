"""Shared UI pieces: top menu, submenu bar, footer, scrolling item menu, scanline band and the screen overlay."""
import ast
import io
import math
import os
import time
from datetime import datetime

import cairosvg
import pygame

import game
import settings

# Images already loaded for menu items: (path, width, height) -> (frames, frameorder).
# Rasterising SVGs is slow on a Pi, so each item is only loaded the first time it is selected.
_image_cache = {}


def word_wrap(surf, text, font):
    """Draw text onto surf, wrapping at the surface width. Returns where the text ended."""
    text = str(text)
    font.origin = True
    width, height = surf.get_size()
    line_spacing = font.get_sized_height()
    x, y = 0, line_spacing
    for word in text.split():
        word = word + "  "
        bounds = font.get_rect(word)
        if x + bounds.width + bounds.x >= width:
            x, y = 0, y + line_spacing
        font.render_to(surf, (x, y), word, settings.bright, None, 1)
        x += bounds.width
    return x, y


def load_svg(filename, width, height):
    """Rasterise an SVG, scale it to fit width x (height-10), and tint it Pip-Boy green."""
    png = cairosvg.svg2png(url=filename)
    image = pygame.image.load(io.BytesIO(png), 'converted.png').convert_alpha()

    w, h = image.get_size()
    if h != height:
        scale = min(width / w, (height - 10) / h)
        image = pygame.transform.smoothscale(image, (int(round(w * scale)), int(round(h * scale))))
    image.fill(settings.bright, None, pygame.BLEND_RGBA_MULT)
    return image


def load_item_frames(folder, width, height):
    """Load an animation folder: every .png/.svg in name order, plus an optional frameorder.py
    (`frameorder = [0, 1, 1, 2, ...]`) giving the order to play them in. Cached."""
    key = (folder, width, height)
    if key not in _image_cache:
        frames, frameorder = [], []
        for filename in sorted(os.listdir(folder)):
            path = folder + "/" + filename
            if filename.endswith(".png"):
                frames.append(pygame.image.load(path).convert_alpha())
            elif filename.endswith(".svg"):
                frames.append(load_svg(path, width, height))
            elif filename == "frameorder.py":
                # Read the list as data rather than running the file as code
                with open(path) as f:
                    frameorder = ast.literal_eval(f.read().split("=", 1)[1].strip())
        _image_cache[key] = (frames, frameorder)
    return _image_cache[key]


class TopMenu(game.Entity):
    """The tab bar at the top (STAT INV DATA MAP RADIO) with the bracket around the current tab.
    The owning module sets .label (current tab) and .title (all tab names)."""

    def __init__(self):
        self.label = None
        self.prev_label = 0
        self.title = []
        self.saved_label = None
        super(TopMenu, self).__init__((480, 30))
        self.rect[0] = 0
        self.rect[1] = 0

    def render(self):
        # Hidden (boot screen): blank once, and remember the label for when it comes back
        if settings.hide_top_menu and settings.hide_top_menu != 3:
            self.image.fill((0, 0, 0))
            settings.hide_top_menu = 3
            if self.label:
                self.saved_label = self.label
                self.prev_label = None
                self.label = None
        elif not settings.hide_top_menu:
            if self.saved_label:
                self.label = self.saved_label
                self.saved_label = None

            # Only redraw when the selected tab changes
            if self.label and self.label != self.prev_label:
                self.image.fill((0, 0, 0))
                spacing = 15
                prev_text_width = 40
                text_pos = 70 - spacing - prev_text_width
                for section in self.title:
                    text = settings.RobotoB[18].render(section, True, settings.bright, (0, 0, 0))
                    text_pos = text_pos + prev_text_width + spacing
                    self.image.blit(text, (text_pos, 0))
                    text_width = text.get_rect().width
                    prev_text_width = text_width

                    if section == self.label:
                        # Bracket: line up to the label, hooks either side of it, line on to the edge
                        left, right = text_pos, text_pos + text_width
                        pygame.draw.line(self.image, settings.bright, (0, 25), (left - 10, 25), 2)
                        pygame.draw.line(self.image, settings.bright, (right + 10, 25), (480, 25), 2)
                        pygame.draw.line(self.image, settings.bright, (left - 11, 5), (left - 11, 25), 2)
                        pygame.draw.line(self.image, settings.bright, (left - 12, 5), (left - 3, 5), 2)
                        pygame.draw.line(self.image, settings.bright, (right + 2, 5), (right + 12, 5), 2)
                        pygame.draw.line(self.image, settings.bright, (right + 11, 5), (right + 11, 25), 2)
                    else:
                        pygame.draw.line(self.image, settings.bright, (text_pos - 10, 25), (text_pos + text_width + 10, 25), 2)
                self.prev_label = self.label


class Scanlines(game.Entity):
    """The CRT refresh band: a soft green glow that sweeps down the screen, added on top of everything
    (BLEND_RGB_ADD). Generated here instead of loaded from an image, so it fits the 480 px screen exactly.
    It's built once; each frame only moves it (by time, so it's smooth at any frame rate)."""
    PEAK = 19          # brightest green added at the centre of the band
    HALF = 58          # rows from the centre to where the glow fades out
    SPEED = 200        # pixels per second

    def __init__(self):
        super(Scanlines, self).__init__((settings.WIDTH, 2 * self.HALF + 1))
        self.image = self.make_band(settings.WIDTH, self.HALF, self.PEAK)
        self.rect = self.image.get_rect()
        self.top = -self.rect.height
        self.prev_time = 0

    @staticmethod
    def make_band(width, half, peak):
        """Brightness = cos^2 across the band's height, times a gentle fade towards the left and right edges."""
        h = 2 * half + 1
        column = pygame.Surface((1, h))
        for y in range(h):
            column.set_at((0, y), (0, int(round(peak * math.cos(math.pi / 2 * (y - half) / half) ** 2)), 0))
        row = pygame.Surface((width, 1))
        for x in range(width):
            fade = 0.78 + 0.22 * min(1.0, min(x, width - 1 - x) / 80.0)
            row.set_at((x, 0), (255, int(round(255 * fade)), 255))
        band = pygame.transform.scale(column, (width, h))
        band.blit(pygame.transform.scale(row, (width, h)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return band

    def render(self, *args, **kwargs):
        # Move down by elapsed time; wrap to above the top once fully off the bottom
        now = time.time()
        dt = min(now - self.prev_time, 0.1) if self.prev_time else 0
        self.prev_time = now
        self.top += self.SPEED * dt
        if self.top >= settings.HEIGHT + self.rect.height:
            self.top = -self.rect.height
        self.rect[0] = 0
        self.rect[1] = round(self.top)


class Overlay(game.Entity):
    """Static screen-frame graphic drawn over everything."""

    def __init__(self):
        super(Overlay, self).__init__()
        self.image = pygame.image.load('images/overlay.png').convert_alpha()


class SubMenu(game.Entity):
    """The row of page names under the tab bar (e.g. STATUS SPECIAL PERKS). The owning module sets .menu."""

    def __init__(self):
        super(SubMenu, self).__init__((480, 30))
        self.menu = []
        self.rect[0] = 0
        self.rect[1] = 30
        self.saved_module = None

    def render(self):
        # Hidden (boot/radio): blank once; when shown again, redraw the remembered selection
        if settings.hide_submenu and settings.hide_submenu != 3:
            settings.hide_submenu = 3
            self.image.fill(settings.black)
            self.saved_module = self.selected
        elif not settings.hide_submenu and self.saved_module:
            self.select(self.saved_module)
            self.saved_module = None

    def select(self, module):
        """Highlight page `module` and redraw the bar. If the names don't all fit (INV has 8 pages), the bar
        slides sideways to keep the selected one in view, like the in-game Pip-Boy."""
        self.selected = module
        self.image.fill(settings.black)
        if settings.hide_submenu:
            return
        labels = []
        for m in self.menu:
            # Pad each name with spaces until it is at least 54 px wide
            padding = 1
            text_width = 0
            while text_width < 54:
                spaces = " " * (2 * padding - 1)
                text = settings.RobotoR[14].render("%s%s%s" % (spaces, m, spaces), True, settings.mid, (0, 0, 0))
                text_width = text.get_size()[0]
                padding += 1
            if m == self.selected:
                text = settings.RobotoR[14].render("%s%s%s" % (spaces, m, spaces), True, settings.bright, (0, 0, 0))
            labels.append((m, text))

        left, right = 18, self.image.get_width() - 10
        total = sum(text.get_width() for m, text in labels)
        textoffset = left
        if left + total > right:
            # Centre the selection, without leaving a gap at either end
            before = 0
            for m, text in labels:
                if m == self.selected:
                    centre = before + text.get_width() // 2
                    break
                before += text.get_width()
            else:
                centre = 0
            textoffset = max(right - total, min(left, self.image.get_width() // 2 - centre))
        for m, text in labels:
            self.image.blit(text, (textoffset, 0))
            textoffset += text.get_width()


class Footer(game.Entity):
    """Bottom status bar. sections = [left text, middle text, right text, bar value 0-100 or None, bar centred?],
    or a function returning that list (for live values). "DATE"/"TIME" are replaced by the live date and time.
    Redrawn twice a second."""

    def __init__(self, sections=None):
        super(Footer, self).__init__((480, 50))
        self.source = sections
        self.sections = (sections() if callable(sections) else sections) or []
        self.rect[0] = settings.footer_x
        self.rect[1] = settings.footer_y
        self.padding = 8
        self.animation_time = 0.5
        self.prev_time = 0

    @staticmethod
    def expand(value, old_min, old_max, new_min, new_max):
        """Map value from one range onto another."""
        return (value - old_min) * (new_max - new_min) / (old_max - old_min) + new_min

    @staticmethod
    def time_text():
        now = datetime.now()
        return now.strftime("%m/%d/%Y"), now.strftime("%H:%M:%S")

    def section(self, i, default):
        return self.sections[i] if len(self.sections) > i else default

    def section_text(self, i):
        return str(self.sections[i]) if len(self.sections) > i else None

    def draw_bar(self, start, end, value):
        """Outlined bar graph from x=start to x=end, filled value% of the way."""
        pygame.draw.lines(self.image, settings.light, True, [(start, 5), (end, 5), (end, 14), (start, 14)], 2)
        bar_start = start + 2
        bar_max_width = end - 2 - bar_start + 2
        pygame.draw.rect(self.image, settings.bright, (bar_start, 7, int(self.expand(value, 0, 100, 0, bar_max_width)), 7))

    def text(self, text):
        return settings.RobotoB[12].render(text, True, settings.bright, settings.dark)

    def render(self):
        # Hidden: blank once
        if settings.hide_footer and settings.hide_footer != 3:
            self.image.fill((0, 0, 0))
            settings.hide_footer = 3
            return
        if settings.hide_footer or not self.sections:
            return

        # Throttle: the footer only changes when the clock ticks
        now = time.time()
        if now - self.prev_time < self.animation_time:
            return
        self.prev_time = now

        if callable(self.source):
            self.sections = self.source()
        self.image.fill(settings.dark)
        left, middle, right = self.section_text(0), self.section_text(1), self.section_text(2)
        bar = self.section(3, None)
        bar_centred = self.section(4, False)
        if left == "DATE" or middle == "TIME":
            left, middle = self.time_text()

        # Left text, then a divider
        line_1 = 0
        if left:
            text = self.text(left)
            self.image.blit(text, (self.padding, 3))
            line_1 = text.get_rect().width + self.padding * 3
            if right != "" or middle != "":
                pygame.draw.line(self.image, settings.black, (line_1, 0), (line_1, 30), 3)

        if isinstance(bar, int) and bar_centred:
            # [left | middle [bar] | right]
            text = self.text(right)
            line_2 = 480 - text.get_rect().width - self.padding * 3
            self.image.blit(text, (480 - text.get_rect().width - self.padding, 3))
            pygame.draw.line(self.image, settings.black, (line_2, 0), (line_2, 30), 3)

            text = self.text(middle)
            self.image.blit(text, (line_1 + self.padding, 3))
            self.draw_bar(line_1 + text.get_rect().width + self.padding * 2, line_2 - self.padding, bar)

        elif isinstance(bar, int):
            # [left | middle | right [bar]]
            text = self.text(middle)
            self.image.blit(text, (line_1 + self.padding, 3))
            line_2 = line_1 + text.get_rect().width + self.padding * 2
            pygame.draw.line(self.image, settings.black, (line_2, 0), (line_2, 30), 3)

            text = self.text(right)
            self.image.blit(text, (line_2 + self.padding, 3))
            self.draw_bar(line_2 + text.get_rect().width + self.padding * 2, 480 - self.padding, bar)

        else:
            # [left | middle |        right]
            text = self.text(middle)
            self.image.blit(text, (line_1 + self.padding, 3))
            line_2 = line_1 + text.get_rect().width + self.padding * 2
            if middle != "":
                pygame.draw.line(self.image, settings.black, (line_2, 0), (line_2, 30), 3)

            text = self.text(right)
            self.image.blit(text, (480 - text.get_rect().width - self.padding, 3))


class Menu(game.Entity):
    """Scrolling list of items (max 10 visible) with the selected item's picture, description and stats.
    Each item: [name, quantity, image file/folder, description, [[stat, value], ...]] - trailing parts optional.
    callbacks[i] (optional) is called when item i is selected. box = (x, y, width) of the description/stats box.
    marked(i) (optional) returns True for items to show with the small "equipped / playing" square."""

    def __init__(self, menu_array=None, callbacks=None, selected=0, box=None, marked=None):
        super(Menu, self).__init__((480, 380))
        self.marked = marked
        self.box = box or settings.DESCRIPTION_BOX
        self.source_array = menu_array or []
        self.callbacks = callbacks or []

        self.prev_time = 0
        self.animation_time = 0.2      # seconds per animation frame of the item picture
        self.index = 0                 # frame being shown
        self.frame = 0                 # position in frameorder
        self.images = []
        self.frameorder = []
        self.top_of_menu = 0
        self.max_items = 10
        self.menu_array = self.source_array[:self.max_items]
        self.descriptionbox = pygame.Surface((200, 250))
        self.imagebox = pygame.Surface((150, 120))
        self.saved_selection = 0

        # Scroll arrows, shown when there are more items than fit
        self.arrow_img_up = load_svg("./images/inventory/arrow.svg", 20, 20)
        self.arrow_img_down = pygame.transform.flip(self.arrow_img_up, False, True)

        self.selected = selected
        self.select(self.selected)

        if settings.SOUND_ENABLED:
            self.dial_move_sfx = pygame.mixer.Sound('sounds/pipboy/RotaryVertical/UI_PipBoy_RotaryVertical_01.ogg')
            self.dial_move_sfx.set_volume(settings.VOLUME)

        self.rect[0] = 0
        self.rect[1] = 0

    def select(self, item):
        """Select item number `item`, run its callback, and redraw."""
        if not settings.hide_main_menu:
            self.selected = item
            if len(self.callbacks) > item and self.callbacks[item]:
                self.callbacks[item]()
            self.redraw()

    def handle_action(self, action):
        """dial_up / dial_down move the selection, with a click."""
        if settings.hide_main_menu:
            return
        if action == "dial_up" and self.selected > 0:
            if settings.SOUND_ENABLED:
                self.dial_move_sfx.play()
            self.select(self.selected - 1)
        elif action == "dial_down" and self.selected < len(self.source_array) - 1:
            if settings.SOUND_ENABLED:
                self.dial_move_sfx.play()
            self.select(self.selected + 1)

    def load_item_image(self, image_url):
        """Picture for the selected item: a folder becomes an animation (played by render()); a single file is
        drawn once. Missing or broken images are skipped."""
        self.images = []
        try:
            if os.path.isdir(image_url):
                frames, frameorder = load_item_frames(image_url, self.imagebox.get_width(), self.imagebox.get_height())
                self.images = list(frames)
                self.frameorder = frameorder
                if frameorder:
                    self.frame = 0
            elif image_url:
                self.frameorder = []
                if image_url.endswith(".svg"):
                    graphic = load_svg(image_url, self.imagebox.get_width(), self.imagebox.get_height())
                    self.imagebox.blit(graphic, (0, 0))
                    self.image.blit(self.imagebox, (0, 0))
                else:
                    self.image.blit(pygame.image.load(image_url).convert_alpha(), (0, 0))
        except (OSError, pygame.error, ValueError, SyntaxError) as err:
            print("Menu image %r not loaded: %s" % (image_url, err))

    def draw_details(self, item):
        """Description text and/or stat rows for the selected item, in this menu's box."""
        x, y, width = self.box
        self.descriptionbox = pygame.Surface((width, 250))
        box_pos = (x, y)

        description = item[3] if len(item) > 3 else ""
        if description:
            self.descriptionbox.fill((0, 0, 0))
            word_wrap(self.descriptionbox, description, settings.FreeRobotoR[11])
            self.image.blit(self.descriptionbox, box_pos)

        stats = item[4] if len(item) > 4 else ""
        if stats:
            # One row per stat: name on the left, value right-aligned
            stat_offset = 0
            self.descriptionbox.fill((0, 0, 0))
            for stat in stats:
                stat_text = settings.RobotoB[10].render(" %s " % stat[0], True, settings.bright, settings.dark)
                stat_number = settings.RobotoB[10].render(" %s " % stat[1], True, settings.bright, settings.dark)
                pygame.draw.rect(self.descriptionbox, settings.dark, (0, stat_offset, width, stat_text.get_size()[1]))
                self.descriptionbox.blit(stat_text, (0, stat_offset))
                self.descriptionbox.blit(stat_number, (width - stat_number.get_size()[0], stat_offset))
                stat_offset += stat_text.get_size()[1] + 4
            self.image.blit(self.descriptionbox, box_pos)

    def redraw(self):
        """Redraw the visible list, scrolled so the selection is on screen, plus the selected item's details."""
        self.image.fill((0, 0, 0))

        # Scroll so the selection is the last visible row once it passes the first page
        self.top_of_menu = max(0, self.selected - self.max_items + 1)
        self.menu_array = self.source_array[self.top_of_menu:self.top_of_menu + self.max_items]
        selected_row = self.selected - self.top_of_menu

        offset = 10
        for i, item in enumerate(self.menu_array):
            if i == selected_row:
                # Selected row: black text on a bright bar, plus picture and details
                text = settings.RobotoB[12].render(" %s " % item[0], True, (0, 0, 0), settings.bright)
                number = settings.RobotoB[12].render(" %s " % item[1], True, (0, 0, 0), settings.bright) if len(item) > 1 else None
                pygame.draw.rect(self.image, settings.bright, (0, offset, 200, text.get_size()[1]))
                self.load_item_image(item[2] if len(item) > 2 else "")
                self.draw_details(item)
            else:
                text = settings.RobotoB[12].render(" %s " % item[0], True, settings.bright, (0, 0, 0))
                number = settings.RobotoB[12].render(" %s " % item[1], True, settings.bright, (0, 0, 0)) if len(item) > 1 else None

            if self.marked and self.marked(self.top_of_menu + i):
                # Equipped / playing: a small square left of the name (dark on the selected row's bright bar)
                size = 6
                colour = settings.black if i == selected_row else settings.bright
                pygame.draw.rect(self.image, colour, (9, offset + (text.get_height() - size) // 2, size, size))
            self.image.blit(text, (20, offset))
            if number:
                self.image.blit(number, (200 - number.get_size()[0], offset))
            offset += text.get_size()[1] + 4

        # Scroll arrows
        if len(self.source_array) > len(self.menu_array):
            if self.top_of_menu != 0:
                self.image.blit(self.arrow_img_up, (100, 0))
            if self.top_of_menu != len(self.source_array) - self.max_items:
                self.image.blit(self.arrow_img_down, (100, 200))

    def render(self, *args, **kwargs):
        # Hidden: blank once and remember the selection
        if settings.hide_main_menu and settings.hide_main_menu != 3:
            settings.hide_main_menu = 3
            self.image.fill(settings.black)
            self.saved_selection = self.selected
            return
        if settings.hide_main_menu:
            return

        if self.saved_selection:
            self.select(self.saved_selection)
            self.saved_selection = None

        # Animate the selected item's picture (5 frames a second), following frameorder if it has one
        now = time.time()
        if self.images and now - self.prev_time >= self.animation_time:
            self.prev_time = now
            self.imagebox.fill((0, 0, 0))
            if self.index >= len(self.images):
                self.index = 0
            if self.frameorder:
                if self.frame >= len(self.frameorder):
                    self.frame = 0
                self.index = self.frameorder[self.frame]
                self.frame += 1
            self.imagebox.blit(self.images[self.index], (0, 0))
            self.imagebox.fill(settings.bright, None, pygame.BLEND_RGBA_MULT)
            self.image.blit(self.imagebox, (280, 0))
            self.index += 1
