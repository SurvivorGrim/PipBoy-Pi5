"""MAP tab: a real street map around you, tinted Pip-Boy green, as two pages - WORLD MAP (zoomed out) and
LOCAL MAP (streets). Both share one location, tile cache and downloader (Place).

- Location: settings.MAP_LOCATION if set, else looked up from your IP address (and remembered for offline use).
- Tiles: OpenStreetMap, downloaded in the background when there's internet and cached on disk, so the map works offline for
  places/zoom levels you've seen before. With no location and no cache, the built-in Commonwealth map is shown.
- Icons: pubs, stations, churches, landmarks... around you (settings.MAP_POI), from OpenStreetMap's Overpass API.
  Fetched once per place and cached in maps/poi.json; towns show when zoomed out, more detail when zoomed in.
- Up/Down (the Pi's encoder) zoom out/in (MAP_DIAL_UP_ZOOMS_IN flips it), +/- zoom in/out; the map stays
  centred on you.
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
import pypboy.ui
import settings

MAP_DIR = os.path.join(os.path.dirname(os.path.abspath(settings.__file__)), "maps")
LOCATION_FILE = os.path.join(MAP_DIR, "location.json")
POI_FILE = os.path.join(MAP_DIR, "poi.json")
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


# ---- location icons ----

OVERPASS_URLS = ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter")
POI_RADIUS = 3000           # metres around you for the detailed icons (bigger landmarks and towns reach further)
POI_MAX_AGE = 30 * 86400    # refetch the icons after this long (or when you've moved over a kilometre)

# (OpenStreetMap tag, values) -> icon name in images/map_icons, and the lowest zoom it shows at. First match wins.
POI_TYPES = [
    ("place", ("city", "town"), "City", 8),
    ("place", ("suburb", "village"), "Camp", 11),
    ("military", None, "BOS", 12),
    ("aeroway", ("aerodrome",), "Blimp", 10),
    ("railway", ("station", "halt"), "Railroad", 13),
    ("historic", ("ruins", "castle", "fort"), "Ruins", 13),
    ("historic", ("monument", "memorial"), "Bunker_Hill", 15),
    ("historic", ("ship", "wreck"), "Ship", 13),
    ("tourism", ("museum",), "Government", 14),
    ("tourism", ("attraction", "viewpoint"), "Bunker_Hill", 14),
    ("tourism", ("hotel",), "Camp", 16),
    ("man_made", ("lighthouse",), "Signal", 12),
    ("man_made", ("communications_tower", "mast"), "Radio", 14),
    ("man_made", ("telescope",), "Observatory", 13),
    ("man_made", ("water_tower",), "Water", 15),
    ("man_made", ("works",), "Mine", 14),
    ("leisure", ("park",), "Swamp", 15),
    ("leisure", ("marina",), "Boat", 14),
    ("amenity", ("ferry_terminal",), "Ship", 14),
    ("amenity", ("place_of_worship",), "Church", 15),
    ("amenity", ("police",), "Police", 15),
    ("amenity", ("fire_station",), "Bunker", 15),
    ("amenity", ("hospital",), "Door", 14),
    ("amenity", ("townhall", "courthouse", "library", "bank"), "Government", 15),
    ("amenity", ("school", "university", "college"), "Observatory", 15),
    ("amenity", ("cinema", "theatre", "arts_centre"), "Swan", 15),
    ("amenity", ("pub", "bar", "biergarten", "nightclub"), "Lattern", 16),
    ("amenity", ("fuel",), "Junkyard", 16),
    ("amenity", ("restaurant", "cafe", "fast_food"), "House", 17),
]


def overpass_query(lat, lon):
    """One Overpass query for everything in POI_TYPES: towns and big landmarks from further away."""
    parts = []
    for key, values, icon, min_zoom in POI_TYPES:
        radius = 25000 if min_zoom <= 12 else POI_RADIUS
        kind = "node" if key == "place" else "nwr"
        match = '["%s"]' % key if values is None else '["%s"~"^(%s)$"]' % (key, "|".join(values))
        parts.append('%s(around:%d,%.5f,%.5f)%s;' % (kind, radius, lat, lon, match))
    return "[out:json][timeout:60];(%s);out center qt 2000;" % "".join(parts)


def classify(tags):
    """(icon, lowest zoom) for an OpenStreetMap element's tags, or None."""
    for key, values, icon, min_zoom in POI_TYPES:
        value = tags.get(key)
        if value and (values is None or value in values):
            return icon, min_zoom
    return None


def fetch_pois(lat, lon):
    """[[lat, lon, icon, min_zoom], ...] around (lat, lon) from Overpass (raises if every server fails)."""
    data = urllib.parse.urlencode({"data": overpass_query(lat, lon)}).encode()
    error = None
    for url in OVERPASS_URLS:
        try:
            request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=90) as response:
                reply = response.read()
            elements = json.loads(reply)["elements"]
            break
        except (ValueError, KeyError):
            error = "%s replied with an error page (busy?)" % urllib.parse.urlsplit(url).hostname
        except Exception as err:        # busy (429/504), offline: try the next server
            error = err
    else:
        raise IOError(error)
    pois = []
    for element in elements:
        kind = classify(element.get("tags", {}))
        point = element.get("center", element)
        if kind and "lat" in point:
            pois.append([round(point["lat"], 6), round(point["lon"], 6), kind[0], kind[1]])
    return pois


def distance_km(a, b):
    """Rough distance between two (lat, lon) points."""
    dy = (a[0] - b[0]) * 111.0
    dx = (a[1] - b[1]) * 111.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def load_icon(name, size=14):
    """A map icon (images/map_icons/NAME.svg) as a small green sprite, or None."""
    try:
        return pypboy.ui.load_svg("images/map_icons/%s.svg" % name, size, size + 10)
    except Exception as err:
        print("Map icon %s not loaded: %s" % (name, err))
        return None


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


class Place(object):
    """Where you are, shared by both map pages: the location (and city name), the tile downloader, the tiles in
    memory, and the location icons."""

    MEMORY_TILES = 64        # tiles kept in memory (the rest reload from disk)

    def __init__(self, width, height):
        self.width, self.height = width, height      # map view size, for prefetching
        self.location = None
        self.city = None
        self.version = 0                             # bumped when the location or icons change
        self.tiles = {}                              # (z, x, y) -> tinted Surface
        self.zooms = {}                              # map page -> its current zoom (tiles worth keeping)
        self.pois = []                               # [[lat, lon, icon name, lowest zoom], ...]
        self.loader = TileLoader()
        if settings.MAP_POI:
            threading.Thread(target=self.poi_worker, daemon=True).start()

        # Location: the setting wins; otherwise the last known one now, then the IP lookup in the background
        if settings.MAP_LOCATION:
            self.set_location(settings.MAP_LOCATION, save=False)
        else:
            place = saved_place()
            try:
                self.set_location((float(place["lat"]), float(place["lon"])), save=False, city=place.get("city"))
            except (KeyError, TypeError, ValueError):
                pass
            threading.Thread(target=self.locate, daemon=True).start()

    def locate(self):
        found = locate_by_ip()
        if found:
            lat, lon, city = found
            print("Map: located at %.4f, %.4f" % (lat, lon))
            self.set_location((lat, lon), save=True, city=city)

    def set_location(self, location, save, city=None):
        """Move the map (a move under 100 m only updates the saved city name)."""
        moved = not self.location or distance_km(self.location, location) >= 0.1
        if moved:
            self.location = tuple(location)
        self.city = city
        self.version += 1
        if save:
            os.makedirs(MAP_DIR, exist_ok=True)
            with open(LOCATION_FILE, "w") as f:
                json.dump({"lat": self.location[0], "lon": self.location[1], "city": city}, f)
        if moved:
            self.prefetch()

    def prefetch(self):
        """Queue the tiles for every zoom level around you, so zooming works offline later (the pages' current
        views first)."""
        for zoom in set(self.zooms.values()):
            for key in self.visible_tiles(zoom):
                self.loader.request(*key[:3])
        for zoom in range(settings.MAP_ZOOM_MIN, settings.MAP_ZOOM_MAX + 1):
            for key in self.visible_tiles(zoom):
                self.loader.request(*key[:3], priority=TileLoader.LATER)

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

    # ---- tiles ----

    def collect(self):
        """Take in the tiles that finished loading in the background. Returns the zoom levels that changed."""
        changed = set()
        while not self.loader.ready.empty():
            key, surface = self.loader.ready.get()
            if surface:
                if len(self.tiles) > self.MEMORY_TILES:
                    # Keep memory small on the Pi: forget tiles from zoom levels no page is showing
                    keep = set(self.zooms.values())
                    self.tiles = {k: v for k, v in self.tiles.items() if k[0] in keep}
                self.tiles[key] = surface.convert()
            changed.add(key[0])
        return changed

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

    # ---- icons ----

    def poi_worker(self):
        """Background: keeps the icons for where you are. Uses the cache if it's for here and recent, else asks
        Overpass - retried with growing gaps (an hour, two, ... up to a day) while the servers are busy or you're
        offline, so they're never hammered."""
        done = None                     # location the icons are for
        wait = 3600
        cache = {}
        try:
            with open(POI_FILE) as f:
                cache = json.load(f)
        except (OSError, ValueError):
            pass
        while True:
            location = self.location
            if not location or (done and distance_km(done, location) < 1):
                time.sleep(5)
                continue
            try:
                cached = (cache["lat"], cache["lon"])
                if distance_km(cached, location) < 1:
                    self.pois = cache["pois"]           # show these meanwhile, even if old
                    self.version += 1
                    if time.time() - cache["time"] < POI_MAX_AGE:
                        done = location
                        continue
            except (KeyError, TypeError):
                pass
            try:
                pois = fetch_pois(*location)
            except Exception as err:
                print("Map: location icons not available yet (%s) - retrying in %d min" % (err, wait // 60))
                time.sleep(wait)
                wait = min(wait * 2, 86400)
                continue
            wait = 3600
            done = location
            self.pois = pois
            self.version += 1
            print("Map: %d location icons" % len(pois))
            cache = {"lat": location[0], "lon": location[1], "time": time.time(), "pois": pois}
            os.makedirs(MAP_DIR, exist_ok=True)
            with open(POI_FILE + ".part", "w") as f:
                json.dump(cache, f)
            os.replace(POI_FILE + ".part", POI_FILE)


_place = None


def place(width, height):
    """The one shared Place (created by the first map page)."""
    global _place
    if _place is None:
        _place = Place(width, height)
    return _place


class Module(pypboy.SubModule):
    """One map page. WORLD MAP and LOCAL MAP are this with a different label and starting zoom."""
    label = ""
    zoom = 15
    map_top_edge = 50                        # map starts under the page names
    map_width = 480
    map_height = 248

    def __init__(self, *args, **kwargs):
        super(Module, self).__init__(*args, **kwargs)

        self.mapgrid = TileMap(self.map_width, self.map_height, self.zoom)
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
        """Up/Down (encoder) and +/- zoom, with a click (none at the zoom limits). pause/resume as usual.
        The dial zooms out when turned up unless MAP_DIAL_UP_ZOOMS_IN; + and - always zoom in and out."""
        dial = 1 if getattr(settings, "MAP_DIAL_UP_ZOOMS_IN", False) else -1
        step = {"dial_up": dial, "zoom_in": 1, "dial_down": -dial, "zoom_out": -1}.get(action)
        if step:
            if self.mapgrid.zoom_by(step) and settings.SOUND_ENABLED:
                self.zoom_sfx.play()
        else:
            super(Module, self).handle_action(action, value)

    def handle_resume(self):
        self.mapgrid.needs_redraw = True     # tiles may have arrived while the other page was showing
        super(Module, self).handle_resume()


class WorldMap(Module):
    label = "WORLD MAP"
    zoom = settings.MAP_WORLD_ZOOM


class LocalMap(Module):
    label = "LOCAL MAP"
    zoom = settings.MAP_ZOOM


class TileMap(game.Entity):
    """Draws the tiles around you at this page's zoom, the location icons, and a marker for you in the middle.
    Only redraws when something changed (zoom, location, a tile arriving)."""

    MIN_GAP = 18                     # icons closer than this (pixels) to one already drawn are left out

    def __init__(self, width, height, zoom):
        super(TileMap, self).__init__((width, height))
        self.width, self.height = width, height
        self.zoom = max(settings.MAP_ZOOM_MIN, min(settings.MAP_ZOOM_MAX, zoom))
        self.place = place(width, height)
        self.place.zooms[self] = self.zoom
        self.seen_version = -1
        self.needs_redraw = True
        self.zoomed_at = 0
        self.fallback = self.load_fallback()
        self.icons = {}                  # icon name -> Surface (None if it failed to load)

    def zoom_by(self, step):
        """Zoom in (+1) or out (-1) within the limits. Returns True if the zoom changed."""
        zoom = max(settings.MAP_ZOOM_MIN, min(settings.MAP_ZOOM_MAX, self.zoom + step))
        if zoom == self.zoom:
            return False
        self.zoom = zoom
        self.place.zooms[self] = zoom
        self.zoomed_at = time.time()
        self.needs_redraw = True
        return True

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

    def icon(self, name):
        if name not in self.icons:
            self.icons[name] = load_icon(name)
        return self.icons[name]

    def draw_pois(self):
        """Location icons for this zoom: each on a small dark disc, skipping any that would overlap."""
        cx, cy = to_tile_coords(self.place.location[0], self.place.location[1], self.zoom)
        drawn = [(self.width // 2, self.height // 2)]        # keep clear of the you-are-here marker
        for lat, lon, name, min_zoom in sorted(self.place.pois, key=lambda p: p[3]):
            if self.zoom < min_zoom:
                continue
            tx, ty = to_tile_coords(lat, lon, self.zoom)
            x = int(round((tx - cx) * TILE + self.width / 2))
            y = int(round((ty - cy) * TILE + self.height / 2))
            if not (8 <= x < self.width - 8 and 8 <= y < self.height - 8):
                continue
            if any(abs(x - dx) < self.MIN_GAP and abs(y - dy) < self.MIN_GAP for dx, dy in drawn):
                continue
            image = self.icon(name)
            if image:
                drawn.append((x, y))
                pygame.draw.circle(self.image, settings.black, (x, y), 9)
                self.image.blit(image, image.get_rect(center=(x, y)))

    def draw_marker(self):
        """You are here: a ring with a dot, in the centre."""
        centre = (self.width // 2, self.height // 2)
        pygame.draw.circle(self.image, settings.black, centre, 10)        # dark backing so it stands out
        pygame.draw.circle(self.image, settings.bright, centre, 8, 2)
        pygame.draw.circle(self.image, settings.bright, centre, 3)

    def draw_place_label(self):
        """City name (from the IP lookup) in the top-left corner."""
        if not self.place.city:
            return
        text = self.place.city.upper()
        rect = settings.FreeRobotoB[12].get_rect(text)
        pygame.draw.rect(self.image, settings.black, (0, 0, rect.width + 12, 20))
        settings.FreeRobotoB[12].render_to(self.image, (6, 4), text, settings.bright)

    def draw_zoom_label(self):
        text = "ZOOM %d" % self.zoom
        rect = settings.FreeRobotoB[12].get_rect(text)
        pygame.draw.rect(self.image, settings.black, (0, self.height - 20, rect.width + 12, 20))
        settings.FreeRobotoB[12].render_to(self.image, (6, self.height - 16), text, settings.bright)

    def render(self, *args, **kwargs):
        # Tiles finished loading in the background (or failed), a new location or icons: redraw if it matters here
        if self.zoom in self.place.collect():
            self.needs_redraw = True
        if self.place.version != self.seen_version:
            self.seen_version = self.place.version
            self.needs_redraw = True
        if not self.needs_redraw:
            return

        if not self.place.location:
            self.needs_redraw = False
            self.image.blit(self.fallback, (0, 0))
            return

        # Just zoomed: keep the old view up briefly while cached tiles load, rather than flashing black
        visible = self.place.visible_tiles(self.zoom)
        for z, x, y, sx, sy in visible:
            self.place.get_tile(z, x, y)
        if time.time() - self.zoomed_at < 0.4 and any(
                (z, x, y) in self.place.loader.loading for z, x, y, sx, sy in visible):
            return
        self.needs_redraw = False

        self.image.fill((0, 0, 0))
        drawn = 0
        for z, x, y, sx, sy in visible:
            tile = self.place.tiles.get((z, x, y))
            if tile:
                self.image.blit(tile, (sx, sy))
                drawn += 1
        if not drawn:
            # Nothing cached for this view yet
            message = "NO MAP DATA - OFFLINE" if self.place.loader.offline_reported else "DOWNLOADING MAP..."
            rect = settings.FreeRobotoB[18].get_rect(message)
            settings.FreeRobotoB[18].render_to(self.image, ((self.width - rect.width) // 2, self.height // 2 + 24), message, settings.bright)
        else:
            self.draw_pois()
        self.draw_marker()
        self.draw_place_label()
        self.draw_zoom_label()
