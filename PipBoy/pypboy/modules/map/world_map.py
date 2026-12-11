"""MAP tab: a real street map around you, tinted Pip-Boy green.

- Location: settings.MAP_LOCATION if set, else looked up from your IP address (and remembered for offline use).
- Tiles: OpenStreetMap, downloaded in the background when there's internet and cached on disk, so the map works offline for
  places/zoom levels you've seen before. With no location and no cache, the built-in Commonwealth map is shown.
- Up/Down (the Pi's encoder) and +/- zoom in and out; the map stays centred on you.
"""
import http.client
import itertools
import json
import math
import os
import queue
import threading
import time
import urllib.parse
import urllib.request

import numpy as np
import pygame

import game
import pypboy
import settings

MAP_DIR = os.path.join(os.path.dirname(os.path.abspath(settings.__file__)), "maps")
LOCATION_FILE = os.path.join(MAP_DIR, "location.json")
TILE = 256                                  # tile size in pixels (standard web-map tiles)
USER_AGENT = "PipBoy-Map/1.0 (personal Pip-Boy replica)"   # tile servers ask apps to identify themselves


def fetch(url, timeout=8):
    """Download url and return the bytes (raises on any failure)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def locate_by_ip():
    """(lat, lon, city) from your public IP address, or None. Tries two free services. City-level accuracy
    at best."""
    services = (
        ("https://ipinfo.io/json",
         lambda d: tuple(float(v) for v in d["loc"].split(",")) + (d.get("city") or None,)),
        ("https://ipwho.is/", lambda d: (float(d["latitude"]), float(d["longitude"]), d.get("city") or None)),
    )
    for url, parse in services:
        try:
            return parse(json.loads(fetch(url, timeout=5)))
        except Exception as err:     # network down, service refusing, unexpected reply: try the next one
            print("Map: location lookup via %s failed (%s)" % (url, err))
    return None


def saved_place():
    """The remembered location as a dict (lat, lon, city), or {} if there isn't one."""
    try:
        with open(LOCATION_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def to_tile_coords(lat, lon, zoom):
    """Latitude/longitude -> fractional tile x, y at this zoom (Web Mercator, as used by all web maps)."""
    n = 2 ** zoom
    lat = max(min(lat, 85.0511), -85.0511)
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def tint(surface):
    """Map tile -> Pip-Boy green: bright outlines where the map changes (roads, buildings, coastlines) over a dim
    inverted fill (light areas dark, dark lines/text bright). MAP_EDGE and MAP_FILL set the strengths."""
    rgb = pygame.surfarray.array3d(surface).astype(np.float32)
    luminance = rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11
    edges = np.maximum(np.abs(np.diff(luminance, axis=0, append=luminance[-1:, :])),
                       np.abs(np.diff(luminance, axis=1, append=luminance[:, -1:])))
    green = edges * settings.MAP_EDGE + (255 - luminance) * settings.MAP_FILL + 12
    out = np.zeros_like(rgb)
    out[..., 1] = np.clip(green, 0, settings.bright[1])
    result = pygame.Surface(surface.get_size())
    pygame.surfarray.blit_array(result, out.astype(np.uint8))
    return result


class TileLoader(object):
    """Background downloader: tiles go into MAP_DIR/tiles/z/x/y.png. Tiles on screen jump the queue; the rest
    are prefetched for offline use. Two workers, each keeping its connection open (a new HTTPS handshake per
    tile can take seconds). A tile that fails isn't retried for 20 s, so the server isn't hammered.
    A separate thread loads cached tiles from disk and tints them, so the UI thread never stalls on it.
    Results arrive on .ready as (key, surface), or (key, None) when a download failed."""

    WORKERS = 2           # OpenStreetMap's tile policy: at most 2 connections
    RETRY_AFTER = 20      # seconds before retrying a tile that failed (e.g. offline)
    NOW, LATER = 0, 1     # priorities: on screen, prefetch

    def __init__(self):
        self.wanted = queue.PriorityQueue()
        self.queued = {}            # (z, x, y) -> best priority it's queued with
        self.failed = {}            # (z, x, y) -> time it failed
        self.ready = queue.Queue()  # (key, tinted surface or None) for the UI thread
        self.disk = queue.Queue()   # cached tiles to load + tint
        self.loading = set()
        self.counter = itertools.count()
        self.offline_reported = False
        for n in range(self.WORKERS):
            threading.Thread(target=self.run, args=("abcd"[n],), daemon=True).start()
        threading.Thread(target=self.run_disk, daemon=True).start()

    @staticmethod
    def path(z, x, y):
        return os.path.join(MAP_DIR, "tiles", str(z), str(x), "%d.png" % y)

    def request(self, z, x, y, priority=NOW):
        """Ask for a tile (no-op if already queued at this priority or better, or it failed recently)."""
        key = (z, x, y)
        if self.queued.get(key, 99) <= priority or time.time() - self.failed.get(key, 0) < self.RETRY_AFTER:
            return
        self.queued[key] = priority
        self.wanted.put((priority, next(self.counter), key))

    def load(self, z, x, y):
        """Load a cached tile in the background (no-op if it's already being loaded)."""
        key = (z, x, y)
        if key not in self.loading:
            self.loading.add(key)
            self.disk.put(key)

    def run_disk(self):
        while True:
            key = self.disk.get()
            try:
                self.ready.put((key, tint(pygame.image.load(self.path(*key)))))
            except (OSError, pygame.error):
                # Missing or corrupt file: fetch it again
                try:
                    os.remove(self.path(*key))
                except OSError:
                    pass
                self.request(*key)
            finally:
                self.loading.discard(key)

    def run(self, subdomain):
        connection = None
        while True:
            priority, _, key = self.wanted.get()
            path = self.path(*key)
            if os.path.exists(path):              # already fetched (e.g. queued twice)
                self.queued.pop(key, None)
                if priority == self.NOW:
                    self.load(*key)
                continue
            url = urllib.parse.urlsplit(settings.MAP_TILE_URL.format(s=subdomain, z=key[0], x=key[1], y=key[2]))
            try:
                for attempt in (1, 2):
                    # A kept-alive connection may have been closed by the server: retry once on a fresh one
                    reused = connection is not None and connection.host == url.hostname
                    if not reused:
                        cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
                        connection = cls(url.hostname, timeout=8)
                    try:
                        connection.request("GET", url.path, headers={"User-Agent": USER_AGENT})
                        response = connection.getresponse()
                        data = response.read()
                        break
                    except (OSError, http.client.HTTPException):
                        connection.close()
                        connection = None
                        if not reused:
                            raise
                if response.status != 200:
                    raise IOError("HTTP %d" % response.status)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path + ".part", "wb") as f:
                    f.write(data)
                os.replace(path + ".part", path)      # never leave a half-written tile in the cache
                if priority == self.NOW:
                    self.load(*key)
                self.offline_reported = False
            except Exception as err:
                connection = None                     # reconnect next time
                self.failed[key] = time.time()
                self.ready.put((key, None))           # let the map redraw (it shows an offline message)
                if not self.offline_reported:
                    self.offline_reported = True
                    print("Map: tile download failed (%s) - offline? Using cached tiles only." % err)
            finally:
                self.queued.pop(key, None)


class Module(pypboy.SubModule):
    label = ""
    map_top_edge = 30                        # map starts under the tab bar
    map_width = 480
    map_height = 265

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)

        self.mapgrid = TileMap(self.map_width, self.map_height)
        self.mapgrid.rect[0] = 0
        self.mapgrid.rect[1] = self.map_top_edge
        self.add(self.mapgrid)

        self.topmenu = pypboy.ui.TopMenu()
        self.topmenu.label = "MAP"
        self.topmenu.title = settings.MODULE_TEXT
        self.add(self.topmenu)

        self.footer = pypboy.ui.Footer(settings.FOOTER_MAP)
        self.add(self.footer)

        if settings.SOUND_ENABLED:
            self.zoom_sfx = pygame.mixer.Sound('sounds/pipboy/UI_PipBoy_Map_Zoom_01.ogg')
            self.zoom_sfx.set_volume(settings.VOLUME)

    def handle_action(self, action, value=0):
        """Up/Down (encoder) and +/- zoom, with a click (none at the zoom limits). Everything else is ignored."""
        step = {"dial_up": 1, "zoom_in": 1, "dial_down": -1, "zoom_out": -1}.get(action)
        if step and self.mapgrid.zoom_by(step) and settings.SOUND_ENABLED:
            self.zoom_sfx.play()


class TileMap(game.Entity):
    """Draws the tiles around (lat, lon) at the current zoom, with a marker for you in the middle.
    Only redraws when something changed (zoom, location, a tile arriving)."""

    def __init__(self, width, height):
        super(TileMap, self).__init__((width, height))
        self.width, self.height = width, height
        self.zoom = settings.MAP_ZOOM
        self.location = None
        self.city = None
        self.tiles = {}                  # (z, x, y) -> tinted Surface, or None if not available yet
        self.loader = TileLoader()
        self.needs_redraw = True
        self.zoomed_at = 0
        self.fallback = self.load_fallback()

        # Location: the setting wins; otherwise the last known one now, then the IP lookup in the background
        if settings.MAP_LOCATION:
            self.set_location(settings.MAP_LOCATION, save=False)
        else:
            saved, city = self.load_saved_location()
            if saved:
                self.set_location(saved, save=False, city=city)
            threading.Thread(target=self.locate, daemon=True).start()

    # ---- location ----

    def locate(self):
        found = locate_by_ip()
        if found:
            lat, lon, city = found
            print("Map: located at %.4f, %.4f" % (lat, lon))
            self.set_location((lat, lon), save=True, city=city)

    @staticmethod
    def load_saved_location():
        """((lat, lon), city) remembered from the last lookup, or (None, None)."""
        place = saved_place()
        try:
            return (float(place["lat"]), float(place["lon"])), place.get("city")
        except (KeyError, TypeError, ValueError):
            return None, None

    def set_location(self, location, save, city=None):
        self.location = tuple(location)
        self.city = city
        self.needs_redraw = True
        if save:
            os.makedirs(MAP_DIR, exist_ok=True)
            with open(LOCATION_FILE, "w") as f:
                json.dump({"lat": self.location[0], "lon": self.location[1], "city": city}, f)
        self.prefetch()

    def prefetch(self):
        """Queue the tiles for every zoom level around you, so zooming works offline later."""
        for zoom in range(settings.MAP_ZOOM_MIN, settings.MAP_ZOOM_MAX + 1):
            for key in self.visible_tiles(zoom):
                self.loader.request(*key[:3], priority=TileLoader.LATER)

    # ---- zoom ----

    def zoom_by(self, step):
        """Zoom in (+1) or out (-1) within the limits. Returns True if the zoom changed."""
        zoom = max(settings.MAP_ZOOM_MIN, min(settings.MAP_ZOOM_MAX, self.zoom + step))
        if zoom == self.zoom:
            return False
        self.zoom = zoom
        self.zoomed_at = time.time()
        self.needs_redraw = True
        return True

    # ---- tiles ----

    def visible_tiles(self, zoom):
        """[(z, x, y, screen_x, screen_y)] for the tiles covering the view, centred on the location."""
        cx, cy = to_tile_coords(self.location[0], self.location[1], zoom)
        left = cx * TILE - self.width / 2
        top = cy * TILE - self.height / 2
        n = 2 ** zoom
        tiles = []
        for ty in range(int(top // TILE), int((top + self.height) // TILE) + 1):
            if not 0 <= ty < n:
                continue
            for tx in range(int(left // TILE), int((left + self.width) // TILE) + 1):
                tiles.append((zoom, tx % n, ty, round(tx * TILE - left), round(ty * TILE - top)))
        return tiles

    def get_tile(self, z, x, y):
        """Tinted tile if it's in memory; otherwise start loading it (from disk, or download) and return None."""
        key = (z, x, y)
        if key in self.tiles:
            return self.tiles[key]
        if os.path.exists(TileLoader.path(z, x, y)):
            self.loader.load(z, x, y)
        else:
            self.loader.request(z, x, y)
        return None

    # ---- drawing ----

    @staticmethod
    def load_fallback():
        """The built-in Commonwealth map, shown until a location is known."""
        image = pygame.Surface((480, 265))
        try:
            map_surf = pygame.transform.scale(pygame.image.load("./images/worldmap/CompanionWorldMap.png").convert(), (1220, 1220))
            map_surf.fill((30, 150, 0), None, pygame.BLEND_RGBA_MULT)
            image.blit(map_surf, (0, 0), area=pygame.Rect(310, 200, 470, 500))
        except (OSError, pygame.error) as err:
            print("Failed to load local map image:", err)
        return image

    def draw_marker(self):
        """You are here: a ring with a dot, in the centre."""
        centre = (self.width // 2, self.height // 2)
        pygame.draw.circle(self.image, settings.black, centre, 10)        # dark backing so it stands out
        pygame.draw.circle(self.image, settings.bright, centre, 8, 2)
        pygame.draw.circle(self.image, settings.bright, centre, 3)

    def draw_place_label(self):
        """City name (from the IP lookup) in the top-left corner."""
        if not self.city:
            return
        text = self.city.upper()
        rect = settings.FreeRobotoB[12].get_rect(text)
        pygame.draw.rect(self.image, settings.black, (0, 0, rect.width + 12, 20))
        settings.FreeRobotoB[12].render_to(self.image, (6, 4), text, settings.bright)

    def draw_zoom_label(self):
        text = "ZOOM %d" % self.zoom
        rect = settings.FreeRobotoB[12].get_rect(text)
        pygame.draw.rect(self.image, settings.black, (0, self.height - 20, rect.width + 12, 20))
        settings.FreeRobotoB[12].render_to(self.image, (6, self.height - 16), text, settings.bright)

    def render(self, *args, **kwargs):
        # Tiles finished loading in the background (or failed): store them, redraw if they're at this zoom
        while not self.loader.ready.empty():
            key, surface = self.loader.ready.get()
            if surface:
                if len(self.tiles) > 48:
                    # Keep memory small on the Pi: forget tiles from other zoom levels (they reload from disk)
                    self.tiles = {k: v for k, v in self.tiles.items() if k[0] == self.zoom}
                self.tiles[key] = surface.convert()
            if key[0] == self.zoom:
                self.needs_redraw = True
        if not self.needs_redraw:
            return

        if not self.location:
            self.needs_redraw = False
            self.image.blit(self.fallback, (0, 0))
            return

        # Just zoomed: keep the old view up briefly while cached tiles load, rather than flashing black
        visible = self.visible_tiles(self.zoom)
        for z, x, y, sx, sy in visible:
            self.get_tile(z, x, y)
        if time.time() - self.zoomed_at < 0.4 and any(
                (z, x, y) in self.loader.loading for z, x, y, sx, sy in visible):
            return
        self.needs_redraw = False

        self.image.fill((0, 0, 0))
        drawn = 0
        for z, x, y, sx, sy in visible:
            tile = self.tiles.get((z, x, y))
            if tile:
                self.image.blit(tile, (sx, sy))
                drawn += 1
        if not drawn:
            # Nothing cached for this view yet
            message = "NO MAP DATA - OFFLINE" if self.loader.offline_reported else "DOWNLOADING MAP..."
            rect = settings.FreeRobotoB[18].get_rect(message)
            settings.FreeRobotoB[18].render_to(self.image, ((self.width - rect.width) // 2, self.height // 2 + 24), message, settings.bright)
        self.draw_marker()
        self.draw_place_label()
        self.draw_zoom_label()
